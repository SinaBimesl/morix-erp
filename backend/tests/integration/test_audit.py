"""Read catalog/security events through User Manager's audit API, on PostgreSQL."""

import json
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from app.modules.users.models import AuthSession, User
from tests.conftest import PASSWORD, Account
from tests.integration.conftest import API, CATALOG, Staff, post


def test_catalog_audit_survives_deletion_and_filters_and_paginates(
    admin: Account, staff: Staff, sm: sessionmaker[Session]
) -> None:
    path = f"{CATALOG}/contact-channels"
    row = post(staff.client, path, code="audit-channel", name="Audit channel")
    assert staff.client.patch(f"{path}/{row['id']}", json={"name": "Renamed"}).status_code == 200
    assert staff.client.delete(f"{path}/{row['id']}").status_code == 204
    post(admin.client, path, code="other-actor", name="Other actor")
    assert staff.client.get(f"{path}/{row['id']}").status_code == 404
    assert staff.client.get(f"{API}/audit-events").status_code == 403

    filters = {"actor_id": staff.user_id, "entity_type": "contact_channel", "entity_id": row["id"]}
    response = admin.client.get(f"{API}/audit-events", params=filters)
    assert response.status_code == 200
    events = response.json()
    assert events["total"] == 3
    assert [e["action"] for e in events["items"]] == [
        "contact_channel.deleted",
        "contact_channel.updated",
        "contact_channel.created",
    ]
    assert [e["details"] for e in events["items"]] == [
        {"code": "audit-channel"},
        {"fields": ["name"]},
        {"code": "audit-channel"},
    ]
    for entry in events["items"]:
        assert entry["actor_id"] == staff.user_id
        assert entry["entity_id"] == row["id"]
        assert entry["entity_type"] == "contact_channel"
        assert entry["ip_address"] == "testclient"
        assert datetime.fromisoformat(entry["occurred_at"]).utcoffset() == timedelta(0)
    with sm() as session:
        persisted = set(
            session.scalars(select(AuditEvent.id).where(AuditEvent.entity_id == row["id"]))
        )
    assert {str(i) for i in persisted} == {e["id"] for e in events["items"]}

    page = admin.client.get(
        f"{API}/audit-events", params={**filters, "limit": 1, "offset": 1}
    ).json()
    assert page["total"] == 3
    assert page["items"] == [events["items"][1]]
    timestamp = events["items"][0]["occurred_at"]
    # The lower time boundary is inclusive; the upper boundary is exclusive.
    assert admin.client.get(f"{API}/audit-events", params={**filters, "since": timestamp}).json()[
        "items"
    ] == [events["items"][0]]
    assert (
        admin.client.get(f"{API}/audit-events", params={**filters, "until": timestamp}).json()[
            "items"
        ]
        == events["items"][1:]
    )
    action = admin.client.get(
        f"{API}/audit-events", params={**filters, "action": "contact_channel.updated"}
    ).json()
    assert action["total"] == 1 and action["items"] == [events["items"][1]]


def test_returned_login_failure_commits_only_failure_state_and_safe_audit(
    admin: Account, staff: Staff, sm: sessionmaker[Session]
) -> None:
    password = "private-failed-password"
    response = admin.client.post(
        f"{API}/auth/login", json={"username": "catalog.staff", "password": password}
    )
    assert response.status_code == 401
    events = admin.client.get(
        f"{API}/audit-events", params={"actor_id": staff.user_id, "action": "auth.login_failed"}
    ).json()
    assert events["total"] == 1
    [entry] = events["items"]
    assert entry["entity_id"] == staff.user_id and entry["entity_type"] == "user"
    assert entry["details"] == {"username": "catalog.staff", "reason": "bad_password"}
    user = admin.client.get(f"{API}/users/{staff.user_id}")
    assert user.status_code == 200
    assert staff.client.get(f"{CATALOG}/product-categories").status_code == 200
    with sm() as session:
        assert session.get_one(User, staff.user_id).failed_login_count == 1
        assert (
            len(
                session.scalars(
                    select(AuthSession).where(AuthSession.user_id == staff.user_id)
                ).all()
            )
            == 1
        )
        # Inspect the complete audit stream, including provisioning and login.
        audit_text = json.dumps(
            [
                {"action": e.action, "details": e.details}
                for e in session.scalars(select(AuditEvent))
            ]
        )
    for secret in (PASSWORD, password, staff.token, admin.token, "password_hash", "$argon2"):
        assert secret not in audit_text
