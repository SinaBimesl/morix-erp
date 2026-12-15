from tests.conftest import Account

ORDERS = "/api/v1/sales-orders"
PRODUCTS = "/api/v1/catalog/product-categories"


def test_sales_progress_retains_customer_and_catalog_history(admin: Account) -> None:
    client = admin.client
    customer = client.post("/api/v1/customers", json={"display_name": "Ada"}).json()
    product = client.post(PRODUCTS, json={"code": "bass", "name": "Bass"}).json()
    line = {"product_id": product["id"], "quantity": 2}
    body = {"customer_id": customer["id"], "lines": [line]}
    assert client.post(ORDERS, json={**body, "lines": [line, line]}).status_code == 422
    response = client.post(ORDERS, json=body)
    assert response.status_code == 201, response.text
    order = response.json()
    url = f"{ORDERS}/{order['id']}"
    assert client.get(url).json() == order
    assert client.patch(url, json={"status": "fulfilled"}).status_code == 200
    assert client.patch(url, json={"status": "cancelled"}).status_code == 409
    assert client.get(ORDERS, params={"status": "fulfilled"}).json()["total"] == 1
    assert client.delete(f"{PRODUCTS}/{product['id']}").status_code == 409
    customer_url = f"/api/v1/customers/{customer['id']}"
    assert client.patch(customer_url, json={"is_active": False}).status_code == 200
    assert client.post(ORDERS, json=body).status_code == 422
    assert client.get(url).json()["customer_id"] == customer["id"]
