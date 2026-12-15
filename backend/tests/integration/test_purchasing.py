from tests.conftest import Account

REQUESTS = "/api/v1/purchase-requests"
ORDERS = "/api/v1/purchase-orders"


def test_purchase_request_can_only_be_ordered_once(admin: Account) -> None:
    client = admin.client
    supply = client.post(
        "/api/v1/catalog/supplies", json={"code": "coat", "name": "Clear coat"}
    ).json()
    line = {"supply_id": supply["id"], "quantity": "2.5", "unit": "litre"}
    assert client.post(REQUESTS, json={"lines": [line, line]}).status_code == 422
    response = client.post(REQUESTS, json={"lines": [line]})
    assert response.status_code == 201, response.text
    request = response.json()
    url = f"{REQUESTS}/{request['id']}"
    assert client.get(url).json() == request
    body = {"supplier_name": "Local supplier", "supplier_reference": "ORDER-121"}
    response = client.post(f"{url}/order", json=body)
    assert response.status_code == 201, response.text
    order = response.json()
    assert client.get(url).json()["order_id"] == order["id"]
    assert client.post(f"{url}/order", json=body).status_code == 409
    assert client.post(f"{url}/cancel").status_code == 409
    order_url = f"{ORDERS}/{order['id']}"
    assert client.patch(order_url, json={"status": "received"}).status_code == 200
    assert client.patch(order_url, json={"status": "cancelled"}).status_code == 409
    assert client.get(ORDERS, params={"status": "received"}).json()["total"] == 1

    pending = client.post(REQUESTS, json={"lines": [line]}).json()
    url = f"{REQUESTS}/{pending['id']}"
    assert client.post(f"{url}/cancel").json()["is_cancelled"]
    assert client.post(f"{url}/order", json=body).status_code == 409


def test_parts_can_use_purchasing_and_production_with_one_stock_item(admin: Account) -> None:
    client = admin.client
    products = "/api/v1/catalog/product-categories"
    parent = client.post(
        products, json={"code": "guitar-parts-accessories", "name": "Parts"}
    ).json()
    part = client.post(
        products, json={"code": "pickups", "name": "Pickups", "parent_id": parent["id"]}
    ).json()
    amplifier = client.post(products, json={"code": "amplifier", "name": "Amplifier"}).json()
    inventory = "/api/v1/inventory/items"
    assert (
        client.post(inventory, json={"product_id": part["id"], "unit": "each"}).status_code == 201
    )
    assert (
        client.post(inventory, json={"product_id": part["id"], "unit": "each"}).status_code == 409
    )
    assert (
        client.post(
            "/api/v1/production-orders", json={"product_id": part["id"], "quantity": 3}
        ).status_code
        == 201
    )
    line = {"product_id": part["id"], "unit": "each", "quantity": "3"}
    assert (
        client.post(REQUESTS, json={"lines": [{**line, "product_id": amplifier["id"]}]}).status_code
        == 422
    )
    response = client.post(REQUESTS, json={"lines": [line]})
    assert response.status_code == 201, response.text
    request = response.json()
    assert request["lines"] == [{**line, "quantity": "3.000", "supply_id": None}]
    assert (
        client.post(
            f"{REQUESTS}/{request['id']}/order", json={"supplier_name": "Supplier"}
        ).status_code
        == 201
    )
    assert client.get(inventory).json()["items"][0]["balance"] == "0.000"
