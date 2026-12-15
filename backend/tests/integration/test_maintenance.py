from tests.conftest import Account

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
