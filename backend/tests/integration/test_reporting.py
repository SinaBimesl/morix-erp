from tests.conftest import Account, Login, MakeUser

REPORT = "/api/v1/reports/workload"


def test_reporting_grant_exposes_aggregate_counts_only(
    admin: Account, make_user: MakeUser, login: Login
) -> None:
    report_client = login(make_user(permissions=("reports.read",))).client
    assert report_client.get(REPORT).json() == {
        "repairs": {},
        "purchasing": {},
        "production": {},
        "sales": {},
    }
    client = admin.client
    product = client.post(
        "/api/v1/catalog/product-categories", json={"code": "amplifier", "name": "Amplifier"}
    ).json()
    response = client.post(
        "/api/v1/production-orders", json={"product_id": product["id"], "quantity": 3}
    )
    assert response.status_code == 201, response.text
    assert report_client.get(REPORT).json()["production"] == {"planned": 1}
    url = f"/api/v1/production-orders/{response.json()['id']}"
    assert report_client.get(url).status_code == 403
    response = client.patch(url, json={"status": "in_progress", "completed_quantity": 1})
    assert response.status_code == 200, response.text
    assert report_client.get(REPORT).json()["production"] == {"in_progress": 1}
