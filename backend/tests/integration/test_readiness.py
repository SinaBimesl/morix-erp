"""Regression coverage for the backend readiness review."""

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from app.modules.catalog.seed import seed_catalog
from app.modules.inventory.models import StockItem, StockMovement
from app.modules.purchasing.models import PurchaseLine
from app.modules.users.org_seed import seed_org
from tests.conftest import Account, Login, MakeUser
from tests.database import run_alembic
from tests.integration.conftest import API, CATALOG, post, snapshot
from tests.test_security_concurrency import overlapping, wait_until_blocked_or_done


@pytest.mark.parametrize(
    ("method", "path", "body", "params"),
    [
        ("POST", "/customers", {"display_name": "Ada\x00Lovelace"}, None),
        ("GET", "/customers", None, {"q": "Ada\x00Lovelace"}),
        ("GET", "/users", None, {"offset": 2**63}),
        ("GET", "/audit-events", None, {"action": "\x00"}),
        ("GET", "/audit-events", None, {"since": "0001-01-01T00:00:00+01:00"}),
    ],
)
def test_unrepresentable_postgresql_inputs_return_422(
    admin: Account,
    sm: sessionmaker[Session],
    method: str,
    path: str,
    body: dict[str, str] | None,
    params: dict[str, str | int] | None,
) -> None:
    before = snapshot(sm)
    with TestClient(
        admin.client.app, headers=admin.client.headers, raise_server_exceptions=False
    ) as client:
        response = client.request(method, f"{API}{path}", json=body, params=params)
    assert response.status_code == 422, response.text
    assert response.headers["X-Request-ID"]
    assert snapshot(sm) == before


def test_repair_service_selection_and_item_type_deletion_serialize(
    admin: Account, sm: sessionmaker[Session]
) -> None:
    item = post(admin.client, f"{CATALOG}/repair-item-types", code="guitar", name="Guitar")
    service = post(admin.client, f"{CATALOG}/repair-services", code="setup", name="Setup")
    applicability = f"{CATALOG}/repair-services/{service['id']}/item-types"
    item_path = f"{CATALOG}/repair-item-types/{item['id']}"
    validated, release = threading.Event(), threading.Event()

    def pause_type_lookup(_conn, _cursor, statement, _params, _context, _executemany):
        if "WHERE repair_item_types.id IN" in statement:
            validated.set()
            assert release.wait(15), "test did not release item type validation"

    engine = sm.kw["bind"]
    event.listen(engine, "after_cursor_execute", pause_type_lookup)
    try:
        with (
            TestClient(
                admin.client.app, headers=admin.client.headers, raise_server_exceptions=False
            ) as client,
            ThreadPoolExecutor(max_workers=2) as pool,
        ):
            put = pool.submit(client.put, applicability, json={"item_type_ids": [item["id"]]})
            try:
                assert validated.wait(10), "applicability did not validate the item type"
                delete = pool.submit(client.delete, item_path)
                wait_until_blocked_or_done(sm, delete)
            finally:
                release.set()
            put_response, delete_response = put.result(timeout=10), delete.result(timeout=10)
    finally:
        event.remove(engine, "after_cursor_execute", pause_type_lookup)

    assert (put_response.status_code, delete_response.status_code) == (200, 409)
    assert put_response.json()["item_type_ids"] == [item["id"]]
    assert admin.client.get(item_path).status_code == 200


def test_catalog_patch_returns_the_committed_applicability(
    admin: Account, sm: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    client = admin.client
    item = post(client, f"{CATALOG}/repair-item-types", code="guitar", name="Guitar")
    service = post(client, f"{CATALOG}/repair-services", code="setup", name="Setup")
    url = f"{CATALOG}/repair-services/{service['id']}"
    received = []

    def rename_service() -> int:
        response = client.patch(url, json={"name": "New setup"})
        received.append(response.json())
        return response.status_code

    assert overlapping(
        sm,
        monkeypatch,
        lambda: client.put(f"{url}/item-types", json={"item_type_ids": [item["id"]]}).status_code,
        rename_service,
        "repair_service.item_types_set",
    ) == (200, 200)
    assert received[0]["item_type_ids"] == [item["id"]]
    assert received[0] == client.get(url).json()


@pytest.mark.parametrize("source", ["catalog", "organisation"])
def test_reference_seeds_serialize_with_each_other(
    sm: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    counts = []

    def seed() -> int:
        with sm.begin() as session:
            if source == "catalog":
                count = sum(map(len, seed_catalog(session).values()))
            else:
                count = len(seed_org(session))
        counts.append(count)
        return 0

    action = "product_category.created" if source == "catalog" else "department.created"
    assert overlapping(sm, monkeypatch, seed, seed, action) == (0, 0)
    assert min(counts) == 0
    assert max(counts) > 0
    category, expected_events = (
        ("warranty_category.created", 4) if source == "catalog" else ("department.created", 14)
    )
    with sm() as session:
        events = session.scalars(select(AuditEvent).where(AuditEvent.action == category)).all()
    assert len(events) == expected_events


def test_purchase_order_issuance_excludes_concurrent_request_cancellation(
    admin: Account, sm: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    client = admin.client
    supply = post(client, f"{CATALOG}/supplies", code="paint", name="Paint")
    request = post(
        client,
        f"{API}/purchase-requests",
        lines=[{"supply_id": supply["id"], "quantity": "3", "unit": "l"}],
    )
    url = f"{API}/purchase-requests/{request['id']}"
    assert overlapping(
        sm,
        monkeypatch,
        lambda: client.post(f"{url}/order", json={"supplier_name": "Supplier"}).status_code,
        lambda: client.post(f"{url}/cancel").status_code,
        "purchase_order.created",
    ) == (201, 409)
    current = client.get(url).json()
    assert current["order_id"]
    assert current["is_cancelled"] is False
    assert client.get(f"{API}/purchase-orders").json()["total"] == 1


def test_sale_intake_rechecks_customer_after_concurrent_deactivation(
    admin: Account,
    sm: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
    make_user: MakeUser,
    login: Login,
) -> None:
    client = admin.client
    customer = post(client, f"{API}/customers", display_name="Ada")
    product = post(client, f"{CATALOG}/product-categories", code="amplifier", name="Amplifier")
    seller = login(make_user(permissions=("sales.manage",)))
    body = {"customer_id": customer["id"], "lines": [{"product_id": product["id"], "quantity": 1}]}
    assert overlapping(
        sm,
        monkeypatch,
        lambda: (
            client.patch(f"{API}/customers/{customer['id']}", json={"is_active": False}).status_code
        ),
        lambda: seller.client.post(f"{API}/sales-orders", json=body).status_code,
        "customer.updated",
    ) == (200, 422)
    assert client.get(f"{API}/sales-orders").json()["total"] == 0


def test_concurrent_stock_replay_commits_one_movement_and_audit_event(
    admin: Account, sm: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    client = admin.client
    supply = post(client, f"{CATALOG}/supplies", code="paint", name="Paint")
    stock = post(client, f"{API}/inventory/items", supply_id=supply["id"], unit="l")
    url = f"{API}/inventory/items/{stock['id']}/movements"
    body = {"request_id": str(uuid.uuid4()), "delta": "2.5", "reason": "Delivery"}
    responses = []

    def apply_movement() -> int:
        response = client.post(url, json=body)
        responses.append(response.json())
        return response.status_code

    assert overlapping(
        sm, monkeypatch, apply_movement, apply_movement, "stock_movement.posted"
    ) == (201, 201)
    assert responses[0] == responses[1]
    assert client.get(url).json()["items"] == responses[:1]
    with sm() as session:
        rows = session.scalars(
            select(AuditEvent).where(AuditEvent.action == "stock_movement.posted")
        ).all()
    assert len(rows) == 1
    assert rows[0].entity_id == responses[0]["id"]


def test_finite_quantity_migration_preserves_existing_work(
    admin: Account, sm: sessionmaker[Session]
) -> None:
    client = admin.client
    supply = post(client, f"{CATALOG}/supplies", code="paint", name="Paint")
    stock = post(client, f"{API}/inventory/items", supply_id=supply["id"], unit="l")
    post(
        client,
        f"{API}/inventory/items/{stock['id']}/movements",
        request_id=str(uuid.uuid4()),
        delta="3.1",
        reason="Opening quantity",
    )
    post(
        client,
        f"{API}/purchase-requests",
        lines=[{"supply_id": supply["id"], "quantity": "4.2", "unit": "l"}],
    )
    engine = sm.kw["bind"]
    expected = snapshot(sm)
    run_alembic(engine, "downgrade", "0011")

    with engine.begin() as conn:
        conn.execute(update(PurchaseLine).values(quantity=text("'NaN'::numeric")))
    with pytest.raises(IntegrityError) as migration_error:
        run_alembic(engine, "upgrade", "0012")
    assert migration_error.value.orig.sqlstate == "23514"
    with engine.begin() as conn:
        assert conn.scalar(text("SELECT version_num FROM alembic_version")) == "0011"
        assert conn.scalar(select(PurchaseLine.quantity)).is_nan()
        # A check added before the failing check must roll back with the revision.
        conn.execute(update(StockItem).values(balance=text("'NaN'::numeric")))
        stock_row = expected["stock_items"][0]
        conn.execute(
            update(StockItem).values(balance=stock_row.balance, updated_at=stock_row.updated_at)
        )
        conn.execute(
            update(PurchaseLine).values(quantity=expected["purchase_request_lines"][0].quantity)
        )

    run_alembic(engine, "upgrade", "head")
    restored = snapshot(sm)
    # The later sourcing revision adds surrogate IDs to existing purchase lines.
    previous_lines, restored_lines = (
        expected.pop("purchase_request_lines"),
        restored.pop("purchase_request_lines"),
    )
    assert [row[1:] for row in previous_lines] == [row[1:] for row in restored_lines]
    assert restored == expected
    expected = snapshot(sm)

    for column in (
        StockItem.balance,
        StockMovement.delta,
        StockMovement.balance_after,
        PurchaseLine.quantity,
    ):
        with pytest.raises(IntegrityError) as error, engine.begin() as conn:
            conn.execute(update(column.class_).values({column: text("'NaN'::numeric")}))
        assert error.value.orig.sqlstate == "23514"
    assert snapshot(sm) == expected


def test_receiving_producing_and_shipping_require_explicit_stock_transactions(
    admin: Account,
    make_user: MakeUser,
    login: Login,
) -> None:
    client = admin.client
    supply = post(client, f"{CATALOG}/supplies", code="paint", name="Paint")
    product = post(client, f"{CATALOG}/product-categories", code="amplifier", name="Amplifier")
    customer = post(client, f"{API}/customers", display_name="Ada")
    staff = login(
        make_user(
            permissions=(
                "purchasing.manage",
                "inventory.manage",
                "inventory.read",
                "production.manage",
                "sales.manage",
                "reports.read",
            )
        )
    ).client
    inventory = f"{API}/inventory/items"
    paint = post(staff, inventory, supply_id=supply["id"], unit="l")
    amp = post(staff, inventory, product_id=product["id"], unit="each")

    def move(stock_id: str, delta: str) -> None:
        post(
            staff,
            f"{inventory}/{stock_id}/movements",
            request_id=str(uuid.uuid4()),
            delta=delta,
            reason="Workshop entry",
        )

    requested = post(
        staff,
        f"{API}/purchase-requests",
        lines=[{"supply_id": supply["id"], "quantity": "10", "unit": "l"}],
    )
    purchase = post(
        staff, f"{API}/purchase-requests/{requested['id']}/order", supplier_name="Supplier"
    )
    assert (
        staff.patch(
            f"{API}/purchase-orders/{purchase['id']}", json={"status": "received"}
        ).status_code
        == 200
    )
    assert staff.get(f"{inventory}/{paint['id']}/movements").json()["total"] == 0
    move(paint["id"], "10")

    production = post(staff, f"{API}/production-orders", product_id=product["id"], quantity=2)
    production_url = f"{API}/production-orders/{production['id']}"
    assert (
        staff.patch(
            production_url, json={"status": "in_progress", "completed_quantity": 1}
        ).status_code
        == 200
    )
    assert (
        staff.patch(
            production_url, json={"status": "completed", "completed_quantity": 2}
        ).status_code
        == 200
    )
    assert staff.get(f"{inventory}/{amp['id']}/movements").json()["total"] == 0
    move(amp["id"], "2")

    sale = post(
        staff,
        f"{API}/sales-orders",
        customer_id=customer["id"],
        lines=[{"product_id": product["id"], "quantity": 1}],
    )
    assert (
        staff.patch(f"{API}/sales-orders/{sale['id']}", json={"status": "fulfilled"}).status_code
        == 200
    )
    assert staff.get(f"{inventory}/{amp['id']}/movements").json()["total"] == 1
    move(amp["id"], "-1")
    assert staff.get(f"{inventory}/{amp['id']}").json()["balance"] == "1.000"
    assert staff.get(f"{inventory}/{paint['id']}").json()["balance"] == "10.000"
    assert staff.get(f"{API}/reports/workload").json() == {
        "repairs": {},
        "purchasing": {"received": 1},
        "production": {"completed": 1},
        "sales": {"fulfilled": 1},
    }
    assert staff.get(f"{API}/sales-orders/{sale['id']}").status_code == 403
