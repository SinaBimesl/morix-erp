from tests.conftest import Account
from tests.test_security_concurrency import overlapping

CATALOG = "/api/v1/catalog"
EQUIPMENT = "/api/v1/equipment"


def test_equipment_history_retains_catalog_links(admin: Account) -> None:
    client = admin.client
    compressor = client.post(
        f"{CATALOG}/equipment-types", json={"name": "Compressor", "code": "compressor"}
    ).json()
    spray_gun = client.post(
        f"{CATALOG}/equipment-types", json={"name": "Spray gun", "code": "spray-gun"}
    ).json()
    task = client.post(
        f"{CATALOG}/maintenance-tasks",
        json={"name": "Oil check", "code": "oil", "equipment_type_id": compressor["id"]},
    ).json()
    other = client.post(
        f"{CATALOG}/maintenance-tasks",
        json={"name": "Wash", "code": "wash", "equipment_type_id": spray_gun["id"]},
    ).json()
    body = {"code": "compressor-a", "name": "Compressor A", "equipment_type_id": compressor["id"]}
    response = client.post(EQUIPMENT, json=body)
    assert response.status_code == 201, response.text
    asset = response.json()
    assert client.post(EQUIPMENT, json=body).status_code == 409
    url = f"{EQUIPMENT}/{asset['id']}"
    history = f"{url}/maintenance"
    assert client.get(url).json() == asset
    assert client.post(history, json={"task_id": other["id"]}).status_code == 422
    assert (
        client.post(
            history, json={"task_id": task["id"], "performed_at": "2099-12-01T00:00:00Z"}
        ).status_code
        == 422
    )
    response = client.post(
        history,
        json={"task_id": task["id"], "performed_at": "2026-01-01T10:00:00+03:30"},
    )
    assert response.status_code == 201, response.text
    record = response.json()
    assert record["performed_at"] == "2026-01-01T06:30:00Z"
    assert record["recorded_by_id"] == str(admin.user.id)
    assert client.patch(url, json={"is_active": False}).status_code == 200
    assert client.post(history, json={"task_id": task["id"]}).status_code == 409
    assert client.get(history).json()["items"] == [record]
    assert client.delete(f"{CATALOG}/maintenance-tasks/{task['id']}").status_code == 409


def test_periodic_maintenance_and_backdated_history(admin: Account, sm, monkeypatch) -> None:
    client = admin.client
    equipment_type = client.post(
        f"{CATALOG}/equipment-types", json={"code": "press", "name": "Press"}
    ).json()
    task = client.post(
        f"{CATALOG}/maintenance-tasks",
        json={"code": "clean", "name": "Clean", "equipment_type_id": equipment_type["id"]},
    ).json()
    asset = client.post(
        EQUIPMENT,
        json={"code": "press-a", "name": "Press A", "equipment_type_id": equipment_type["id"]},
    ).json()
    schedules = f"{EQUIPMENT}/{asset['id']}/maintenance-schedules"
    due = f"{EQUIPMENT}/maintenance-due"
    body = {"task_id": task["id"], "interval_days": 30, "next_due_at": "2026-01-01T00:00:00Z"}
    response = client.post(schedules, json=body)
    assert response.status_code == 201, response.text
    path = f"{schedules}/{response.json()['id']}"
    assert client.post(schedules, json=body).status_code == 409
    assert client.get(due).json()["total"] == 1
    history = f"{EQUIPMENT}/{asset['id']}/maintenance"
    assert overlapping(
        sm,
        monkeypatch,
        lambda: (
            client.post(
                history, json={"task_id": task["id"], "performed_at": "2026-01-05T00:00:00Z"}
            ).status_code
        ),
        lambda: (
            client.post(
                history, json={"task_id": task["id"], "performed_at": "2026-01-03T00:00:00Z"}
            ).status_code
        ),
        "maintenance_entry.created",
    ) == (201, 201)
    schedule = client.get(schedules).json()["items"][0]
    assert schedule["next_due_at"] == "2026-02-04T00:00:00Z"
    assert client.get(history).json()["total"] == 2
    assert client.get(due, params={"due_by": "2026-01-20T00:00:00Z"}).json()["total"] == 0
    assert client.patch(path, json={"is_active": False}).status_code == 200
    assert client.get(due).json()["total"] == 0
