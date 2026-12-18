"""Atomicity across real handlers, auth, business tables and the shared audit log."""

import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import ExceptionContext, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core import audit
from tests.conftest import PASSWORD, Account
from tests.integration.conftest import API, CATALOG, Staff, post, snapshot


@dataclass
class Mutation:
    client: TestClient
    method: str
    path: str
    body: dict[str, Any] | None
    status: int
    action: str
    tables: set[str]
    actor_id: str


CASES = (
    "category-create",
    "category-update",
    "category-delete",
    "role-permissions",
    "role-delete",
    "department-create",
    "team-member-set",
    "team-member-remove",
    "team-delete",
    "user-create",
    "user-deactivate",
    "user-roles",
    "user-reset",
    "repair-replace",
    "repair-intake",
    "repair-stage",
    "stock-movement",
    "purchase-issue",
    "sale-order",
    "customer-deactivate",
    "equipment-maintenance",
    "scheduled-service",
    "production-progress",
    "warranty-inquiry",
    "warranty-decision",
    "finance-payment",
    "auth-login-failed",
    "auth-change-password",
)


@pytest.fixture(params=CASES)
def mutation(request: pytest.FixtureRequest, admin: Account, staff: Staff) -> Mutation:
    """Set up only through public HTTP interfaces, before taking the DB snapshot."""
    case = request.param
    client, actor = admin.client, str(admin.user.id)
    method, status, body = "POST", 200, {}
    if case.startswith("category-"):
        client, actor = staff.client, staff.user_id
        path, tables = f"{CATALOG}/product-categories", {"product_categories"}
        action = "product_category." + case.removeprefix("category-") + "d"
        if case == "category-create":
            body, status = {"code": "atomic", "name": "Atomic"}, 201
        else:
            category = post(client, path, code="atomic", name="Original")
            path += f"/{category['id']}"
            if case == "category-update":
                method, body = "PATCH", {"name": "Updated"}
            else:
                method, body, status = "DELETE", None, 204
    elif case.startswith("role-"):
        path = f"{API}/roles/{staff.role_id}"
        if case == "role-delete":
            method, body, status = "DELETE", None, 204
            action, tables = "role.deleted", {"roles", "role_permissions", "user_roles"}
        else:
            method, body = "PATCH", {"permissions": ["catalog.read"]}
            action, tables = "role.updated", {"role_permissions"}
    elif case == "department-create":
        path, body, status = f"{API}/departments", {"code": "atomic", "name": "Atomic"}, 201
        action, tables = "department.created", {"departments"}
    elif case.startswith("team-"):
        department = post(client, f"{API}/departments", code="atomic", name="Atomic")
        team = post(client, f"{API}/teams", department_id=department["id"], name="Atomic")
        path = f"{API}/teams/{team['id']}"
        assert client.put(f"{path}/members/{staff.user_id}", json={}).status_code == 200
        if case == "team-delete":
            method, body, status = "DELETE", None, 204
            action, tables = "team.deleted", {"teams", "team_members"}
        else:
            path += f"/members/{staff.user_id}"
            tables = {"team_members"}
            if case == "team-member-set":
                method, body, action = "PUT", {"is_lead": True}, "team.member_set"
            else:
                method, body, action = "DELETE", None, "team.member_removed"
    elif case.startswith("user-"):
        path = f"{API}/users/{staff.user_id}"
        if case == "user-create":
            path, status = f"{API}/users", 201
            body = {
                "username": "atomic",
                "full_name": "Atomic",
                "password": PASSWORD,
                "role_ids": [staff.role_id],
            }
            action, tables = "user.created", {"users", "user_roles"}
        elif case == "user-deactivate":
            method, body = "PATCH", {"is_active": False}
            action, tables = "user.updated", {"users", "auth_sessions"}
        elif case == "user-roles":
            method, body, path = "PUT", {"role_ids": []}, f"{path}/roles"
            action, tables = "user.roles_changed", {"user_roles"}
        else:
            path, body, status = (
                f"{path}/reset-password",
                {"new_password": "a replacement password"},
                204,
            )
            action, tables = "user.password_reset", {"users", "auth_sessions"}
    elif case == "repair-replace":
        client, actor = staff.client, staff.user_id
        items = [
            post(client, f"{CATALOG}/repair-item-types", code=c, name=c) for c in ("old", "new")
        ]
        service = post(client, f"{CATALOG}/repair-services", code="atomic", name="Atomic")
        path = f"{CATALOG}/repair-services/{service['id']}/item-types"
        assert client.put(path, json={"item_type_ids": [items[0]["id"]]}).status_code == 200
        method, body = "PUT", {"item_type_ids": [items[1]["id"]]}
        action, tables = "repair_service.item_types_set", {"repair_service_item_types"}
    elif case in {"repair-intake", "repair-stage"}:
        customer = post(client, f"{API}/customers", display_name="Repair contact")
        item = post(client, f"{CATALOG}/repair-item-types", code="repair-item", name="Repair item")
        service = post(client, f"{CATALOG}/repair-services", code="atomic", name="Atomic service")
        applies = f"{CATALOG}/repair-services/{service['id']}/item-types"
        assert client.put(applies, json={"item_type_ids": [item["id"]]}).status_code == 200
        path, status = f"{API}/repair-orders", 201
        body = {
            "customer_id": customer["id"],
            "item_type_id": item["id"],
            "service_ids": [service["id"]],
            "item_description": "Guitar",
            "reported_issue": "Setup",
        }
        tables = {"repair_orders", "repair_stage_events"}
        action = "repair_order.created"
        if case == "repair-stage":
            repair = post(client, path, **body)
            path, method, status = f"{path}/{repair['id']}", "PATCH", 200
            body = {"status": "diagnosed", "transition_note": "Diagnosis"}
            action = "repair_order.updated"
        else:
            tables.add("repair_order_services")
    elif case == "stock-movement":
        supply = post(client, f"{CATALOG}/supplies", code="paint", name="Paint")
        item = post(client, f"{API}/inventory/items", supply_id=supply["id"], unit="litre")
        path, status = f"{API}/inventory/items/{item['id']}/movements", 201
        body = {"request_id": str(uuid.uuid4()), "delta": "2.5", "reason": "Delivery"}
        action, tables = "stock_movement.posted", {"stock_items", "stock_movements"}
    elif case == "purchase-issue":
        supply = post(client, f"{CATALOG}/supplies", code="paint", name="Paint")
        requested = post(
            client,
            f"{API}/purchase-requests",
            lines=[{"supply_id": supply["id"], "quantity": "10", "unit": "litre"}],
        )
        path, status = f"{API}/purchase-requests/{requested['id']}/order", 201
        body = {"supplier_name": "A supplier"}
        action, tables = "purchase_order.created", {"purchase_requests", "purchase_orders"}
    elif case == "sale-order":
        customer = post(client, f"{API}/customers", display_name="Sales contact")
        product = post(client, f"{CATALOG}/product-categories", code="amp", name="Amplifier")
        path, status = f"{API}/sales-orders", 201
        body = {
            "customer_id": customer["id"],
            "lines": [{"product_id": product["id"], "quantity": 3}],
        }
        action, tables = "sales_order.created", {"sales_orders", "sales_order_lines"}
    elif case == "customer-deactivate":
        customer = post(client, f"{API}/customers", display_name="Repair contact")
        method, path, body = "PATCH", f"{API}/customers/{customer['id']}", {"is_active": False}
        action, tables = "customer.updated", {"customers"}
    elif case in {"equipment-maintenance", "scheduled-service"}:
        kind = post(client, f"{CATALOG}/equipment-types", code="compressor", name="Compressor")
        task = post(
            client,
            f"{CATALOG}/maintenance-tasks",
            code="oil",
            name="Check oil",
            equipment_type_id=kind["id"],
        )
        equipment = post(
            client, f"{API}/equipment", code="unit", name="Unit", equipment_type_id=kind["id"]
        )
        path, status = f"{API}/equipment/{equipment['id']}/maintenance", 201
        body = {"task_id": task["id"]}
        action, tables = "maintenance_entry.created", {"maintenance_entries"}
        if case == "scheduled-service":
            post(
                client,
                f"{path}-schedules",
                task_id=task["id"],
                interval_days=12,
                next_due_at="2026-01-01T00:00:00Z",
            )
            tables.add("maintenance_schedules")
    elif case == "production-progress":
        product = post(client, f"{CATALOG}/product-categories", code="amplifier", name="Amplifier")
        order = post(client, f"{API}/production-orders", product_id=product["id"], quantity=2)
        path, method = f"{API}/production-orders/{order['id']}", "PATCH"
        body = {"status": "in_progress", "completed_quantity": 1}
        action, tables = (
            "production_order.progress_recorded",
            {"production_orders", "production_stage_events"},
        )
    elif case == "warranty-inquiry":
        customer = post(client, f"{API}/customers", display_name="Warranty contact")
        category = post(client, f"{CATALOG}/warranty-categories", code="guitar", name="Guitar")
        path, status = f"{API}/warranty-inquiries", 201
        body = {
            "customer_id": customer["id"],
            "category_id": category["id"],
            "summary": "Inquiry",
        }
        action, tables = "warranty_inquiry.created", {"warranty_inquiries"}
    elif case == "warranty-decision":
        customer = post(client, f"{API}/customers", display_name="Warranty contact")
        category = post(client, f"{CATALOG}/warranty-categories", code="guitar", name="Guitar")
        claim = post(
            client,
            f"{API}/warranty-claims",
            customer_id=customer["id"],
            category_id=category["id"],
            summary="Claim",
        )
        path, method = f"{API}/warranty-claims/{claim['id']}", "PATCH"
        assert client.patch(path, json={"status": "in_review"}).status_code == 200
        body = {"status": "approved", "decision_reason": "Manual review"}
        action, tables = "warranty_claim.advanced", {"warranty_claims"}
    elif case == "finance-payment":
        record = post(
            client,
            f"{API}/finance/records",
            kind="income",
            description="Manual",
            currency="IRR",
            amount="100.00",
        )
        parent = f"{API}/finance/records/{record['id']}"
        assert client.patch(f"{parent}/status", json={"status": "open"}).status_code == 200
        path, status = f"{parent}/payments", 201
        body = {"request_id": str(uuid.uuid4()), "amount": "10", "currency": "IRR"}
        action, tables = "payment.recorded", {"financial_records", "finance_payments"}
    elif case == "auth-login-failed":
        path, status, actor = f"{API}/auth/login", 401, staff.user_id
        body = {"username": "catalog.staff", "password": "wrong password"}
        action, tables = "auth.login_failed", {"users"}
    else:
        assert case == "auth-change-password"
        client, actor, path, status = (
            staff.client,
            staff.user_id,
            f"{API}/auth/change-password",
            204,
        )
        body = {"current_password": PASSWORD, "new_password": "a replacement password"}
        action, tables = "auth.password_changed", {"users"}
    return Mutation(client, method, path, body, status, action, tables, actor)


@pytest.mark.parametrize("failure", [None, "audit-write", "commit"])
def test_business_changes_and_audit_are_atomic(
    mutation: Mutation,
    failure: str | None,
    sm: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before = snapshot(sm)
    injected = []
    db_errors: list[IntegrityError] = []
    engine = sm.kw["bind"]
    original = audit.record

    def capture_error(context: ExceptionContext) -> None:
        assert isinstance(context.sqlalchemy_exception, IntegrityError)
        db_errors.append(context.sqlalchemy_exception)

    def broken_audit(*args: Any, **kwargs: Any) -> audit.AuditEvent:
        row = original(*args, **kwargs)
        row.action = None  # type: ignore[assignment]  # Trigger PostgreSQL's NOT NULL constraint.
        injected.append("audit-write")
        return row

    def broken_commit(session: Session) -> None:
        # Flush business data AND valid audit rows first, then fail in PostgreSQL.
        session.flush()
        injected.append("commit")
        session.add(audit.AuditEvent(action=None))
        session.flush()

    if failure == "audit-write":
        monkeypatch.setattr(audit, "record", broken_audit)
    if failure:
        event.listen(engine, "handle_error", capture_error)
    if failure == "commit":
        event.listen(sm, "before_commit", broken_commit)
    try:
        with TestClient(
            mutation.client.app,
            headers=mutation.client.headers,
            raise_server_exceptions=False,
        ) as client:
            response = client.request(mutation.method, mutation.path, json=mutation.body)
    finally:
        if failure == "commit":
            event.remove(sm, "before_commit", broken_commit)
        if failure:
            event.remove(engine, "handle_error", capture_error)

    after = snapshot(sm)
    if failure:
        # Catalog deletion translates a flush integrity error into its existing 409 contract.
        expected = (
            409
            if failure == "audit-write" and mutation.action == "product_category.deleted"
            else 500
        )
        assert response.status_code == expected, response.text
        assert len(response.headers.get_list("x-request-id")) == 1
        assert injected == [failure]
        [error] = db_errors
        assert error.orig.sqlstate == "23502"
        assert error.orig.diag.column_name == "action"
        assert after == before  # Includes old relationships, sessions, counts and audit rows.
    else:
        assert response.status_code == mutation.status, response.text
        assert {name for name in after if after[name] != before[name]} == mutation.tables | {
            "audit_events"
        }
        with sm() as session:
            old_ids = {row.id for row in before["audit_events"]}
            added = list(
                session.scalars(select(audit.AuditEvent).where(audit.AuditEvent.id.not_in(old_ids)))
            )
            assert len(added) == 1
            assert added[0].action == mutation.action
            assert str(added[0].actor_id) == mutation.actor_id
            assert added[0].entity_type == (
                "user" if mutation.action.startswith("auth.") else mutation.action.split(".")[0]
            )
            assert added[0].entity_id
            assert added[0].ip_address == "testclient"
            assert added[0].occurred_at.utcoffset() == timedelta(0)
