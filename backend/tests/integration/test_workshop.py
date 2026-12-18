import uuid
from decimal import Decimal

from tests.integration.conftest import API, CATALOG, post


def test_production_worklog_costs_and_history(admin, make_user, login):
    client = admin.client
    product = post(client, f"{CATALOG}/product-categories", code="amplifier", name="Amplifier")
    production = post(client, f"{API}/production-orders", product_id=product["id"], quantity=2)
    path = f"{API}/production-orders/{production['id']}"
    worker = login(make_user(permissions=("production.read", "production.manage")))
    assigned = client.put(path + "/assignees", json={"assignee_ids": [str(worker.user.id)]})
    assert assigned.status_code == 200
    assert worker.client.get(path + "/assignees").json() == [str(worker.user.id)]
    body = {
        "request_id": str(uuid.uuid4()),
        "kind": "labor",
        "note": "Workshop work",
        "staff_id": str(worker.user.id),
        "quantity": "1.500",
        "unit": "hour",
        "performed_at": "2026-12-18T10:00:00Z",
    }
    entry = post(worker.client, path + "/worklog", **body)
    assert post(worker.client, path + "/worklog", **body) == entry
    assert (
        worker.client.post(path + "/worklog", json={**body, "quantity": "2.000"}).status_code == 409
    )
    assert worker.client.get(path + "/costs").status_code == 403
    assert "amount" not in worker.client.get(path + "/worklog").text
    cost = post(
        client,
        path + "/costs",
        request_id=str(uuid.uuid4()),
        description="Internal only",
        amount="10.0001",
        currency="USD",
    )
    assert Decimal(cost["amount"]) == Decimal("10.0001")
    assert client.get(f"{API}/finance/records").json()["total"] == 0
    assert (
        client.patch(path, json={"status": "in_progress", "completed_quantity": 1}).status_code
        == 200
    )
    assert (
        client.patch(path, json={"status": "completed", "completed_quantity": 2}).status_code == 200
    )
    history = client.get(path + "/history").json()["items"]
    assert [row["status"] for row in history] == ["planned", "in_progress", "completed"]
    assert all(row["actor_id"] == str(admin.user.id) for row in history)
    assert (
        worker.client.post(
            path + "/worklog", json={**body, "request_id": str(uuid.uuid4())}
        ).status_code
        == 409
    )
    assert post(worker.client, path + "/worklog", **body) == entry
    assert client.put(path + "/assignees", json={"assignee_ids": []}).status_code == 409


def test_stock_deactivation_retains_ledger_and_replay(admin):
    client = admin.client
    supply = post(client, f"{CATALOG}/supplies", code="material", name="Material")
    item = post(client, f"{API}/inventory/items", supply_id=supply["id"], unit="kg")
    path = f"{API}/inventory/items/{item['id']}"
    body = {"request_id": str(uuid.uuid4()), "delta": "1", "reason": "Receipt"}
    entry = post(client, path + "/movements", **body)
    assert client.patch(path, json={"is_active": False}).status_code == 409
    post(client, path + "/movements", request_id=str(uuid.uuid4()), delta="-1", reason="Correction")
    assert client.patch(path, json={"is_active": False}).status_code == 200
    assert client.get(f"{API}/inventory/items").json()["total"] == 0
    assert client.get(path + "/movements").json()["total"] == 2
    assert post(client, path + "/movements", **body) == entry
    assert (
        client.post(path + "/movements", json={**body, "request_id": str(uuid.uuid4())}).status_code
        == 409
    )
    assert client.patch(path, json={"is_active": True}).status_code == 200


def test_repair_material_journal_keeps_stock_and_finance_independent(admin):
    client = admin.client
    customer = post(client, f"{API}/customers", display_name="Repair contact")
    item_type = post(client, f"{CATALOG}/repair-item-types", code="guitar", name="Guitar")
    repair = post(
        client,
        f"{API}/repair-orders",
        customer_id=customer["id"],
        item_type_id=item_type["id"],
        item_description="Guitar",
        reported_issue="Setup",
    )
    supply = post(client, f"{CATALOG}/supplies", code="paint", name="Paint")
    stock = post(client, f"{API}/inventory/items", supply_id=supply["id"], unit="ml")
    path = f"{API}/repair-orders/{repair['id']}"
    body = {
        "kind": "material",
        "request_id": str(uuid.uuid4()),
        "stock_item_id": stock["id"],
        "quantity": "12.125",
        "unit": "ml",
        "note": "Operational material",
        "performed_at": "2026-12-18T10:00:00Z",
    }
    assert client.post(path + "/worklog", json={**body, "unit": "kg"}).status_code == 422
    entry = post(client, path + "/worklog", **body)
    assert Decimal(entry["quantity"]) == Decimal("12.125")
    assert client.get(path + "/worklog").json()[0] == entry
    assert client.get(f"{API}/inventory/items/{stock['id']}").json()["balance"] == "0.000"
    assert client.get(f"{API}/finance/records").json()["total"] == 0
    assert client.patch(path, json={"status": "cancelled"}).status_code == 200
    assert (
        client.post(path + "/worklog", json={**body, "request_id": str(uuid.uuid4())}).status_code
        == 409
    )
