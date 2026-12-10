"""User Manager -> catalog -> Core audit, without bypassing route dependencies."""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from app.core.db import utcnow
from app.modules.users.models import AuthSession
from app.modules.users.security import hash_token
from tests.conftest import PASSWORD, Account, Login, MakeUser
from tests.integration.conftest import API, CATALOG, Staff, post

CATEGORIES = f"{CATALOG}/product-categories"


def test_staff_onboarding_password_gate_organisation_and_catalog(admin: Account) -> None:
    department = post(admin.client, f"{API}/departments", code="paint", name="Paint")
    team = post(admin.client, f"{API}/teams", department_id=department["id"], name="Workshop")
    role = post(
        admin.client,
        f"{API}/roles",
        code="reference-editor",
        name="Reference editor",
        permissions=["catalog.read", "catalog.manage"],
    )
    user = post(
        admin.client,
        f"{API}/users",
        username="new.staff",
        full_name="New Staff",
        department_id=department["id"],
        role_ids=[role["id"]],
        password=PASSWORD,
    )
    member = admin.client.put(f"{API}/teams/{team['id']}/members/{user['id']}", json={})
    assert member.status_code == 200
    assert member.json()["members"][0]["user_id"] == user["id"]
    response = admin.client.post(
        f"{API}/auth/login", json={"username": user["username"], "password": PASSWORD}
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    with TestClient(admin.client.app, headers={"Authorization": f"Bearer {token}"}) as client:
        assert client.get(CATEGORIES).status_code == 403
        changed = client.post(
            f"{API}/auth/change-password",
            json={"current_password": PASSWORD, "new_password": "a different password"},
        )
        assert changed.status_code == 204
        assert client.get(f"{API}/auth/me").json()["department_id"] == department["id"]
        assert client.get(CATEGORIES).status_code == 200
        category = post(client, CATEGORIES, code="workshop", name="Workshop")
        assert client.get(f"{API}/users").status_code == 403
        assert client.get(f"{API}/teams").status_code == 403
        assert client.get(f"{API}/audit-events").status_code == 403
        events = admin.client.get(
            f"{API}/audit-events",
            params={"actor_id": user["id"], "action": "product_category.created"},
        ).json()
        assert events["total"] == 1
        assert events["items"][0]["entity_id"] == category["id"]


@pytest.mark.parametrize("change", ["edit-role", "unassign-role", "delete-role"])
def test_catalog_access_tracks_role_changes_without_relogin(
    admin: Account, staff: Staff, change: str
) -> None:
    assert staff.client.get(CATEGORIES).status_code == 200
    post(staff.client, CATEGORIES, code="before", name="Before")
    if change == "edit-role":
        response = admin.client.patch(f"{API}/roles/{staff.role_id}", json={"permissions": []})
    elif change == "unassign-role":
        response = admin.client.put(f"{API}/users/{staff.user_id}/roles", json={"role_ids": []})
    else:
        response = admin.client.delete(f"{API}/roles/{staff.role_id}")
    assert response.status_code in (200, 204), response.text
    assert staff.client.get(f"{API}/auth/me").status_code == 200  # session remains valid
    assert staff.client.get(f"{API}/auth/me").json()["permissions"] == []
    assert staff.client.get(CATEGORIES).status_code == 403
    assert (
        staff.client.post(CATEGORIES, json={"code": "denied", "name": "Denied"}).status_code == 403
    )

    if change == "delete-role":
        role = post(admin.client, f"{API}/roles", code="replacement", name="Replacement")
        staff.role_id = role["id"]
    assert (
        admin.client.patch(
            f"{API}/roles/{staff.role_id}", json={"permissions": ["catalog.read"]}
        ).status_code
        == 200
    )
    assert (
        admin.client.put(
            f"{API}/users/{staff.user_id}/roles", json={"role_ids": [staff.role_id]}
        ).status_code
        == 200
    )
    assert staff.client.get(CATEGORIES).status_code == 200
    assert (
        staff.client.post(CATEGORIES, json={"code": "denied", "name": "Denied"}).status_code == 403
    )
    assert (
        admin.client.patch(
            f"{API}/roles/{staff.role_id}", json={"permissions": ["catalog.read", "catalog.manage"]}
        ).status_code
        == 200
    )
    post(staff.client, CATEGORIES, code="after", name="After")


@pytest.mark.parametrize(
    "revoke", ["logout", "deactivate", "reset-password", "change-password", "expire"]
)
def test_session_revocation_reaches_catalog_reads_and_writes(
    admin: Account, staff: Staff, sm: sessionmaker[Session], revoke: str
) -> None:
    # A second login proves password changes revoke other sessions, keeping the caller's.
    second = admin.client.post(
        f"{API}/auth/login", json={"username": "catalog.staff", "password": PASSWORD}
    )
    assert second.status_code == 200
    with TestClient(
        admin.client.app,
        headers={"Authorization": f"Bearer {second.json()['access_token']}"},
    ) as current:
        if revoke == "logout":
            assert staff.client.post(f"{API}/auth/logout").status_code == 204
        elif revoke == "deactivate":
            assert (
                admin.client.patch(
                    f"{API}/users/{staff.user_id}", json={"is_active": False}
                ).status_code
                == 200
            )
        elif revoke == "reset-password":
            assert (
                admin.client.post(
                    f"{API}/users/{staff.user_id}/reset-password",
                    json={"new_password": "another temporary password"},
                ).status_code
                == 204
            )
        elif revoke == "change-password":
            assert (
                current.post(
                    f"{API}/auth/change-password",
                    json={"current_password": PASSWORD, "new_password": "a different password"},
                ).status_code
                == 204
            )
            assert current.get(CATEGORIES).status_code == 200
        else:
            with sm() as session, session.begin():
                row = session.scalars(
                    select(AuthSession).where(AuthSession.token_hash == hash_token(staff.token))
                ).one()
                row.expires_at = utcnow()
        for method, path, body in (
            ("GET", CATEGORIES, None),
            ("POST", CATEGORIES, {"code": "revoked", "name": "Revoked"}),
            ("GET", f"{API}/auth/me", None),
        ):
            response = staff.client.request(method, path, json=body)
            assert response.status_code == 401
            assert response.headers["www-authenticate"] == "Bearer"
        assert admin.client.get(CATEGORIES).json() == []


def test_catalog_permissions_cannot_be_gained_through_user_administration(
    admin: Account, staff: Staff, make_user: MakeUser, login: Login, sm: sessionmaker[Session]
) -> None:
    manager = login(make_user(permissions=("users.manage", "users.assign_roles", "roles.manage")))
    with sm() as session:
        before = set(session.scalars(select(AuditEvent.id)))
    responses = [
        manager.client.post(
            f"{API}/roles",
            json={"code": "escalate", "name": "Escalate", "permissions": ["catalog.manage"]},
        ),
        manager.client.put(
            f"{API}/users/{manager.user.id}/roles", json={"role_ids": [staff.role_id]}
        ),
        manager.client.post(
            f"{API}/users/{staff.user_id}/reset-password",
            json={"new_password": "take over catalog"},
        ),
        manager.client.patch(f"{API}/users/{staff.user_id}", json={"is_active": False}),
        manager.client.patch(f"{API}/roles/{staff.role_id}", json={"permissions": []}),
        manager.client.delete(f"{API}/roles/{staff.role_id}"),
    ]
    assert [r.status_code for r in responses] == [403] * len(responses)
    assert manager.client.get(CATEGORIES).status_code == 403
    assert staff.client.get(CATEGORIES).status_code == 200
    assert admin.client.get(f"{API}/roles/{staff.role_id}").json()["permissions"] == [
        "catalog.manage",
        "catalog.read",
    ]
    with sm() as session:
        assert set(session.scalars(select(AuditEvent.id))) == before
        text = json.dumps([e.details for e in session.scalars(select(AuditEvent))])
    for secret in (PASSWORD, manager.token, staff.token, "take over catalog"):
        assert secret not in text
