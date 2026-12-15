import uuid

from sqlalchemy.orm import Session, sessionmaker

from app.modules.repairs.models import RepairOrder
from tests.conftest import Account
from tests.database import run_alembic

REPAIRS = "/api/v1/repair-orders"
CATALOG = "/api/v1/catalog"


def test_repair_lifecycle_and_catalog_reference_history(admin: Account) -> None:
    client = admin.client
    customer = client.post("/api/v1/customers", json={"display_name": "Ada"}).json()
    item_type = client.post(
        f"{CATALOG}/repair-item-types", json={"code": "acoustic", "name": "Acoustic"}
    ).json()
    service = client.post(
        f"{CATALOG}/repair-services", json={"code": "setup", "name": "Setup"}
    ).json()
    body = {
        "customer_id": customer["id"],
        "item_type_id": item_type["id"],
        "reported_issue": "Uneven action",
        "item_description": "Acoustic guitar",
        "service_ids": [service["id"], service["id"]],
    }
    assert client.post(REPAIRS, json=body).status_code == 422
    applies = f"{CATALOG}/repair-services/{service['id']}/item-types"
    assert client.put(applies, json={"item_type_ids": [item_type["id"]]}).status_code == 200
    response = client.post(REPAIRS, json=body)
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["service_ids"] == [service["id"]]
    assert data["status"] == "received"
    path = f"{REPAIRS}/{data['id']}"
    assert client.get(path).json() == data

    assert client.patch(path, json={"status": "completed"}).status_code == 409
    assert client.patch(path, json={"service_ids": None}).status_code == 422
    assert client.patch(path, json={"status": "in_progress"}).status_code == 409
    assert client.patch(path, json={"status": "diagnosed"}).status_code == 422
    stages = [
        ("diagnosed", "Check fret height"),
        ("approved", None),
        ("in_progress", None),
        ("quality_control", None),
        ("in_progress", "Repeat the setup"),
        ("quality_control", None),
        ("ready_for_handover", None),
        ("handed_over", None),
    ]
    for status, note in stages:
        response = client.patch(path, json={"status": status, "transition_note": note})
        assert response.status_code == 200, response.text
    assert client.patch(path, json={"status": "handed_over"}).status_code == 200
    assert client.patch(path, json={"status": "received"}).status_code == 409
    assert client.get(REPAIRS, params={"status": "handed_over"}).json()["total"] == 1
    history = client.get(f"{path}/history").json()["items"]
    assert [(entry["status"], entry["note"]) for entry in history] == [
        ("received", None),
        *stages,
    ]
    assert all(entry["actor_id"] == history[0]["actor_id"] for entry in history)

    assert client.put(applies, json={"item_type_ids": []}).status_code == 200
    assert client.get(path).json()["service_ids"] == [service["id"]]
    assert client.delete(f"{CATALOG}/repair-services/{service['id']}").status_code == 409
    assert client.delete(f"{CATALOG}/repair-item-types/{item_type['id']}").status_code == 409
    assert (
        client.patch(f"/api/v1/customers/{customer['id']}", json={"is_active": False}).status_code
        == 200
    )
    assert client.post(REPAIRS, json={**body, "service_ids": []}).status_code == 422


def test_repair_keeps_prior_services_when_catalog_availability_changes(admin: Account) -> None:
    client = admin.client
    customer = client.post("/api/v1/customers", json={"display_name": "Ada"}).json()
    item_type = client.post(
        f"{CATALOG}/repair-item-types", json={"code": "acoustic", "name": "Acoustic"}
    ).json()
    item_url = f"{CATALOG}/repair-item-types/{item_type['id']}"
    service_ids = []
    for code in ("setup", "refret", "clean"):
        created = client.post(f"{CATALOG}/repair-services", json={"code": code, "name": code})
        assert created.status_code == 201
        service_id = created.json()["id"]
        service_ids.append(service_id)
        response = client.put(
            f"{CATALOG}/repair-services/{service_id}/item-types",
            json={"item_type_ids": [item_type["id"]]},
        )
        assert response.status_code == 200
    setup, refret, clean = service_ids
    response = client.post(
        REPAIRS,
        json={
            "customer_id": customer["id"],
            "item_type_id": item_type["id"],
            "item_description": "Guitar",
            "reported_issue": "Uneven action",
            "service_ids": [setup, refret],
        },
    )
    assert response.status_code == 201
    url = f"{REPAIRS}/{response.json()['id']}"
    assert (
        client.patch(f"{CATALOG}/repair-services/{setup}", json={"is_active": False}).status_code
        == 200
    )
    assert client.patch(item_url, json={"is_active": False}).status_code == 200

    response = client.patch(url, json={"service_ids": [setup]})
    assert response.status_code == 200, response.text
    assert response.json()["service_ids"] == [setup]
    assert client.patch(url, json={"service_ids": [setup, clean]}).status_code == 422
    assert client.get(url).json()["service_ids"] == [setup]
    assert (
        client.patch(url, json={"status": "diagnosed", "transition_note": "Fret wear"}).status_code
        == 200
    )


def test_legacy_repair_lifecycle_survives_upgrade(
    admin: Account, sm: sessionmaker[Session]
) -> None:
    client = admin.client
    customer = client.post("/api/v1/customers", json={"display_name": "Ada"}).json()
    item_type = client.post(
        f"{CATALOG}/repair-item-types", json={"code": "guitar", "name": "Guitar"}
    ).json()
    engine = sm.kw["bind"]
    run_alembic(engine, "downgrade", "0013")
    ids = {}
    with sm() as session, session.begin():
        for status in ("completed", "in_progress"):
            repair = RepairOrder(
                customer_id=uuid.UUID(customer["id"]),
                item_type_id=uuid.UUID(item_type["id"]),
                item_description="Historical guitar",
                reported_issue="Setup",
                status=status,
            )
            session.add(repair)
            session.flush()
            ids[status] = repair.id
    run_alembic(engine, "upgrade", "head")
    completed = f"{REPAIRS}/{ids['completed']}"
    assert client.get(completed).json()["status"] == "completed"
    assert client.get(f"{completed}/history").json()["total"] == 0
    assert client.patch(completed, json={"status": "quality_control"}).status_code == 409
    in_progress = f"{REPAIRS}/{ids['in_progress']}"
    assert client.patch(in_progress, json={"status": "quality_control"}).status_code == 200
    [stage] = client.get(f"{in_progress}/history").json()["items"]
    assert stage["previous_status"] == "in_progress"
