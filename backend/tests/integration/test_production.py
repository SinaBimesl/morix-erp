from app.modules.catalog.cli import main
from tests.conftest import Account

ORDERS = "/api/v1/production-orders"
PRODUCTS = "/api/v1/catalog/product-categories"


def test_production_scope_and_progress(admin: Account) -> None:
    assert main(["seed"]) == 0
    client = admin.client
    products = {row["code"]: row["id"] for row in client.get(PRODUCTS).json()}
    assert (
        client.post(ORDERS, json={"product_id": products["guitar"], "quantity": 2}).status_code
        == 422
    )
    for code in ("classical-guitar", "acoustic-guitar"):
        invalid = client.post(
            PRODUCTS,
            json={"code": code, "name": code, "parent_id": products["guitar-parts-accessories"]},
        )
        assert invalid.status_code == 201, invalid.text
        assert (
            client.post(
                ORDERS, json={"product_id": invalid.json()["id"], "quantity": 1}
            ).status_code
            == 422
        )
    for code in (
        "guitar-parts-accessories",
        "electric-guitar-8-string",
        "bass-guitar-5-string",
        "amplifier-rg10",
        "bass-guitar-preamp-bartolini",
        "electric-guitar-preamp-active",
    ):
        response = client.post(ORDERS, json={"product_id": products[code], "quantity": 3})
        assert response.status_code == 201, response.text
    order = response.json()
    url = f"{ORDERS}/{order['id']}"
    assert (
        client.patch(url, json={"status": "completed", "completed_quantity": 3}).status_code == 409
    )
    assert (
        client.patch(url, json={"status": "cancelled", "completed_quantity": 1}).status_code == 409
    )
    assert (
        client.patch(url, json={"status": "in_progress", "completed_quantity": 2}).status_code
        == 200
    )
    assert (
        client.patch(url, json={"status": "in_progress", "completed_quantity": 1}).status_code
        == 409
    )
    assert (
        client.patch(url, json={"status": "completed", "completed_quantity": 2}).status_code == 409
    )
    assert (
        client.patch(url, json={"status": "completed", "completed_quantity": 3}).status_code == 200
    )
    assert client.get(url).json()["completed_quantity"] == 3
    assert client.get(ORDERS, params={"status": "completed"}).json()["total"] == 1
