from tests.conftest import Account

CUSTOMERS = "/api/v1/customers"
CHANNELS = "/api/v1/catalog/contact-channels"


def test_customer_directory_and_historical_channel(admin: Account) -> None:
    client = admin.client
    channel = client.post(CHANNELS, json={"code": "phone", "name": "Phone"}).json()
    body = {"display_name": "Ada", "phone": " 555-0100 ", "contact_channel_id": channel["id"]}
    response = client.post(CUSTOMERS, json=body)
    assert response.status_code == 201, response.text
    data = response.json()
    path = f"{CUSTOMERS}/{data['id']}"
    assert data["phone"] == "555-0100"
    assert client.get(path).json() == data

    page = client.get(CUSTOMERS, params={"q": "ada", "limit": 1}).json()
    assert page == {"items": [data], "total": 1, "limit": 1, "offset": 0}
    assert client.get(CUSTOMERS, params={"offset": 1}).json()["items"] == []
    assert client.patch(path, json={"phone": None, "is_active": False}).status_code == 200
    assert client.get(CUSTOMERS).json()["total"] == 0
    assert client.get(CUSTOMERS, params={"include_inactive": True}).json()["total"] == 1
    assert client.get(path).json()["phone"] is None
    assert client.get(path).json()["contact_channel_id"] == channel["id"]

    channel_path = f"{CHANNELS}/{channel['id']}"
    assert client.delete(channel_path).status_code == 409
    assert client.patch(channel_path, json={"is_active": False}).status_code == 200
    assert client.post(CUSTOMERS, json=body).status_code == 422
    assert client.patch(path, json={"display_name": None}).status_code == 422
