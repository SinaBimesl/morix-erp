"""Rules specific to individual catalog lists."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from tests.catalog.conftest import API, Create
from tests.conftest import Account

UNKNOWN = "00000000-0000-0000-0000-000000000000"


# --- repair services and the item types they apply to (BR-REP-2) --------------


def _set_item_types(account: Account, service_id: str, ids: list[str]) -> Any:
    return account.client.put(
        f"{API}/repair-services/{service_id}/item-types", json={"item_type_ids": ids}
    )


def test_repair_service_item_types_can_be_set_and_replaced(
    manager: Account, create: Create, sm: sessionmaker[Session]
) -> None:
    a, b, c = (create("/repair-item-types", code=code, name=code) for code in ("ta", "tb", "tc"))
    service = create("/repair-services", code="setup", name="Setup")
    assert service["item_type_ids"] == []

    response = _set_item_types(manager, service["id"], [a["id"], b["id"]])
    assert response.status_code == 200, response.text
    assert set(response.json()["item_type_ids"]) == {a["id"], b["id"]}

    # Keep b, drop a, add c.
    response = _set_item_types(manager, service["id"], [b["id"], c["id"], c["id"]])
    assert response.status_code == 200, response.text
    assert set(response.json()["item_type_ids"]) == {b["id"], c["id"]}
    stored = manager.client.get(f"{API}/repair-services/{service['id']}").json()
    assert set(stored["item_type_ids"]) == {b["id"], c["id"]}

    with sm() as session:
        actions = session.scalars(
            select(AuditEvent.action).where(AuditEvent.entity_id == service["id"])
        ).all()
    assert actions.count("repair_service.item_types_set") == 2


def test_repair_service_item_types_are_validated(
    manager: Account, reader: Account, create: Create
) -> None:
    service = create("/repair-services", code="setup", name="Setup")
    assert _set_item_types(manager, service["id"], [UNKNOWN]).status_code == 422
    assert _set_item_types(manager, UNKNOWN, []).status_code == 404
    assert _set_item_types(reader, service["id"], []).status_code == 403


def test_item_type_used_by_a_service_cannot_be_deleted_until_the_service_is(
    manager: Account, create: Create
) -> None:
    item_type = create("/repair-item-types", code="electric", name="Electric")
    service = create("/repair-services", code="refret", name="Refret")
    _set_item_types(manager, service["id"], [item_type["id"]])

    response = manager.client.delete(f"{API}/repair-item-types/{item_type['id']}")
    assert response.status_code == 409
    assert "repair services" in response.json()["detail"]

    # Deleting the service removes its applicability, which frees the item type.
    assert manager.client.delete(f"{API}/repair-services/{service['id']}").status_code == 204
    assert manager.client.delete(f"{API}/repair-item-types/{item_type['id']}").status_code == 204


# --- equipment types, maintenance tasks, supplies (BR-PNT-1..3) ---------------


def test_equipment_type_in_use_cannot_be_deleted(
    manager: Account, create: Create, equipment_type: dict[str, Any]
) -> None:
    eid = equipment_type["id"]
    task = create("/maintenance-tasks", code="grinder-check", name="Check", equipment_type_id=eid)
    response = manager.client.delete(f"{API}/equipment-types/{eid}")
    assert response.status_code == 409
    assert "maintenance tasks" in response.json()["detail"]

    manager.client.delete(f"{API}/maintenance-tasks/{task['id']}")
    supply = create("/supplies", code="grinder", name="Grinder", equipment_type_id=eid)
    response = manager.client.delete(f"{API}/equipment-types/{eid}")
    assert response.status_code == 409
    assert "supplies" in response.json()["detail"]

    manager.client.delete(f"{API}/supplies/{supply['id']}")
    assert manager.client.delete(f"{API}/equipment-types/{eid}").status_code == 204


def test_maintenance_task_needs_a_known_equipment_type(manager: Account) -> None:
    url = f"{API}/maintenance-tasks"
    assert manager.client.post(url, json={"code": "t1", "name": "T"}).status_code == 422
    body = {"code": "t1", "name": "T", "equipment_type_id": UNKNOWN}
    response = manager.client.post(url, json=body)
    assert response.status_code == 422
    assert response.json()["detail"] == "unknown equipment_type_id"


def test_sub_task_must_share_its_parents_equipment_type(
    manager: Account, create: Create, equipment_type: dict[str, Any]
) -> None:
    other = create("/equipment-types", code="lathe", name="Lathe")
    parent = create(
        "/maintenance-tasks", code="clean", name="Clean", equipment_type_id=equipment_type["id"]
    )
    mismatched = {
        "code": "wipe",
        "name": "Wipe",
        "equipment_type_id": other["id"],
        "parent_id": parent["id"],
    }
    response = manager.client.post(f"{API}/maintenance-tasks", json=mismatched)
    assert response.status_code == 422
    assert "same equipment type" in response.json()["detail"]

    # Moving an existing task under a parent of another type is refused too.
    stray = create("/maintenance-tasks", code="oil", name="Oil", equipment_type_id=other["id"])
    response = manager.client.patch(
        f"{API}/maintenance-tasks/{stray['id']}", json={"parent_id": parent["id"]}
    )
    assert response.status_code == 422

    # The equipment type of a task never changes.
    response = manager.client.patch(
        f"{API}/maintenance-tasks/{parent['id']}", json={"equipment_type_id": other["id"]}
    )
    assert response.status_code == 422


def test_supply_can_link_to_and_unlink_from_an_equipment_type(
    manager: Account, create: Create, equipment_type: dict[str, Any]
) -> None:
    supply = create("/supplies", code="grinder", name="Grinder")
    assert supply["equipment_type_id"] is None
    url = f"{API}/supplies/{supply['id']}"

    response = manager.client.patch(url, json={"equipment_type_id": equipment_type["id"]})
    assert response.status_code == 200
    assert response.json()["equipment_type_id"] == equipment_type["id"]

    assert manager.client.patch(url, json={"equipment_type_id": UNKNOWN}).status_code == 422

    response = manager.client.patch(url, json={"equipment_type_id": None})
    assert response.status_code == 200
    assert response.json()["equipment_type_id"] is None
