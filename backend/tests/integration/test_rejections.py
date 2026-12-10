"""Rejected business requests leave data and success audit events unchanged."""

from sqlalchemy.orm import Session, sessionmaker

from tests.conftest import Account, Login, MakeUser
from tests.integration.conftest import CATALOG, Staff, post, snapshot

UNKNOWN = "00000000-0000-0000-0000-000000000000"


def test_rejected_catalog_mutations_preserve_all_data_and_audit(
    admin: Account, staff: Staff, make_user: MakeUser, login: Login, sm: sessionmaker[Session]
) -> None:
    outsider = login(make_user())
    categories = f"{CATALOG}/product-categories"
    root = post(staff.client, categories, code="existing", name="Existing")
    child = post(staff.client, categories, code="child", name="Child", parent_id=root["id"])
    equipment = post(staff.client, f"{CATALOG}/equipment-types", code="linked", name="Linked")
    post(
        staff.client,
        f"{CATALOG}/maintenance-tasks",
        code="task",
        name="Task",
        equipment_type_id=equipment["id"],
    )
    supply = post(staff.client, f"{CATALOG}/supplies", code="supply", name="Original")
    before = snapshot(sm)
    for client, method, path, body, status in (
        (outsider.client, "POST", categories, {"code": "denied", "name": "Denied"}, 403),
        (staff.client, "PATCH", f"{categories}/{UNKNOWN}", {"name": "Missing"}, 404),
        (staff.client, "POST", categories, {"code": "existing", "name": "Duplicate"}, 409),
        (staff.client, "DELETE", f"{CATALOG}/equipment-types/{equipment['id']}", None, 409),
        (staff.client, "PATCH", f"{categories}/{root['id']}", {"parent_id": child["id"]}, 422),
        (
            staff.client,
            "PATCH",
            f"{CATALOG}/supplies/{supply['id']}",
            {"name": "Partial edit", "equipment_type_id": UNKNOWN},
            422,
        ),
        (staff.client, "PATCH", f"{categories}/{root['id']}", {"code": "immutable"}, 422),
    ):
        response = client.request(method, path, json=body)
        assert response.status_code == status, (method, path, response.text)
        assert snapshot(sm) == before
    assert admin.client.get(f"{CATALOG}/supplies/{supply['id']}").json()["name"] == "Original"


def test_readiness_uses_postgresql_without_changing_business_data(
    admin: Account, sm: sessionmaker[Session]
) -> None:
    before = snapshot(sm)
    response = admin.client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
    assert snapshot(sm) == before
