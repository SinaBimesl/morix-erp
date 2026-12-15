from tests.conftest import Account

INQUIRIES = "/api/v1/warranty-inquiries"
CATEGORIES = "/api/v1/catalog/warranty-categories"


def test_capture_and_archive_an_inquiry(admin: Account) -> None:
    client = admin.client
    customer = client.post("/api/v1/customers", json={"display_name": "Ada"}).json()
    category = client.post(CATEGORIES, json={"code": "guitar", "name": "Guitar"}).json()
    body = {"customer_id": customer["id"], "category_id": category["id"], "summary": "Question"}
    response = client.post(INQUIRIES, json=body)
    assert response.status_code == 201, response.text
    data = response.json()
    path = f"{INQUIRIES}/{data['id']}"
    assert client.get(path).json() == data
    assert client.patch(path, json={"is_archived": True}).status_code == 200
    assert client.get(INQUIRIES).json()["total"] == 0
    assert client.get(INQUIRIES, params={"include_archived": True}).json()["total"] == 1
    assert client.delete(f"{CATEGORIES}/{category['id']}").status_code == 409
