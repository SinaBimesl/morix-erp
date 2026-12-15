from tests.conftest import Account
from tests.test_security_concurrency import overlapping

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


def test_claim_decision_workflow_and_conflict(admin: Account, sm, monkeypatch) -> None:
    client = admin.client
    claims = "/api/v1/warranty-claims"
    customer = client.post("/api/v1/customers", json={"display_name": "Ada"}).json()
    category = client.post(CATEGORIES, json={"code": "guitar", "name": "Guitar"}).json()
    body = {"customer_id": customer["id"], "category_id": category["id"], "summary": "Request"}
    response = client.post(claims, json=body)
    assert response.status_code == 201, response.text
    claim = response.json()
    assert claim["status"] == "submitted"
    path = f"{claims}/{claim['id']}"
    approve = {"status": "approved", "decision_reason": "Manually verified"}
    reject = {"status": "rejected", "decision_reason": "Insufficient evidence"}
    assert client.patch(path, json=approve).status_code == 409
    assert client.patch(path, json={"status": "in_review"}).status_code == 200
    assert client.patch(path, json={"status": "approved"}).status_code == 422
    assert overlapping(
        sm,
        monkeypatch,
        lambda: client.patch(path, json=approve).status_code,
        lambda: client.patch(path, json=reject).status_code,
        "warranty_claim.advanced",
    ) == (200, 409)
    decided = client.get(path).json()
    assert decided["decision_reason"] == approve["decision_reason"]
    assert decided["reviewed_by_id"] == decided["decided_by_id"] == str(admin.user.id)
    assert client.patch(path, json=approve).json() == decided
    assert client.get(claims, params={"status": "rejected"}).json()["total"] == 0


def test_configure_manual_coverage_and_link_claim(admin: Account) -> None:
    client = admin.client
    customer = client.post("/api/v1/customers", json={"display_name": "Ada"}).json()
    category = client.post(CATEGORIES, json={"code": "guitar", "name": "Guitar"}).json()
    body = {
        "customer_id": customer["id"],
        "category_id": category["id"],
        "item_reference": "Serial 42",
        "coverage": "Staff-entered coverage",
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_until": "2027-01-01T00:00:00Z",
    }
    path = "/api/v1/warranty-coverages"
    assert client.post(path, json={**body, "valid_until": body["valid_from"]}).status_code == 422
    response = client.post(path, json=body)
    assert response.status_code == 201, response.text
    coverage = response.json()
    claim_body = {
        "customer_id": customer["id"],
        "category_id": category["id"],
        "summary": "Manual review",
        "coverage_id": coverage["id"],
    }
    claim = client.post("/api/v1/warranty-claims", json=claim_body)
    assert claim.status_code == 201, claim.text
    assert client.patch(f"{path}/{coverage['id']}", json={"is_archived": True}).status_code == 200
    assert client.get(path).json()["total"] == 0
    assert client.get(f"{path}/{coverage['id']}").json()["coverage"] == body["coverage"]
    assert client.post("/api/v1/warranty-claims", json=claim_body).status_code == 422
    assert (
        client.get("/api/v1/warranty-claims/" + claim.json()["id"]).json()["coverage_id"]
        == coverage["id"]
    )
