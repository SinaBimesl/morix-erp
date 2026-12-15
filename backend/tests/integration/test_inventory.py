import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

from tests.conftest import Account

STOCK = "/api/v1/inventory/items"


def test_stock_replay_and_concurrent_withdrawals(admin: Account) -> None:
    client = admin.client
    supply = client.post(
        "/api/v1/catalog/supplies", json={"code": "coat", "name": "Clear coat"}
    ).json()
    assert client.post(STOCK, json={"unit": "litre"}).status_code == 422
    body = {"supply_id": supply["id"], "unit": "litre"}
    response = client.post(STOCK, json=body)
    assert response.status_code == 201, response.text
    item = response.json()
    assert client.post(STOCK, json=body).status_code == 409
    url = f"{STOCK}/{item['id']}"
    transactions = f"{url}/movements"
    receipt = {"request_id": str(uuid.uuid4()), "delta": "10", "reason": "Received"}
    original = client.post(transactions, json=receipt)
    assert original.status_code == 201, original.text
    assert client.post(transactions, json=receipt).json() == original.json()
    assert client.post(transactions, json={**receipt, "delta": "11"}).status_code == 409
    barrier = Barrier(2)

    def withdraw(_: int) -> int:
        barrier.wait(timeout=5)
        return client.post(
            transactions, json={"request_id": str(uuid.uuid4()), "delta": "-7", "reason": "Used"}
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(withdraw, range(2))) == [201, 409]
    assert Decimal(client.get(url).json()["balance"]) == Decimal(3)
    assert client.get(transactions).json()["total"] == 2
    assert client.delete(f"/api/v1/catalog/supplies/{supply['id']}").status_code == 409
