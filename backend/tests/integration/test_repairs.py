from tests.conftest import Account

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
    assert client.patch(path, json={"status": "in_progress"}).status_code == 200
    assert client.patch(path, json={"status": "completed"}).status_code == 200
    assert client.patch(path, json={"status": "completed"}).status_code == 200
    assert client.patch(path, json={"status": "received"}).status_code == 409
    assert client.get(REPAIRS, params={"status": "completed"}).json()["total"] == 1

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
    assert client.patch(url, json={"status": "in_progress"}).status_code == 200
