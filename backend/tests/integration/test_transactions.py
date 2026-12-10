"""Atomicity across real handlers, auth, business tables and the shared audit log."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import ExceptionContext, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core import audit
from tests.conftest import PASSWORD, Account
from tests.integration.conftest import API, CATALOG, Staff, post, snapshot


@dataclass
class Mutation:
    client: TestClient
    method: str
    path: str
    body: dict[str, Any] | None
    status: int
    action: str
    tables: set[str]
    actor_id: str


CASES = (
    "category-create",
    "category-update",
    "category-delete",
    "role-permissions",
    "role-delete",
    "department-create",
    "team-member-set",
    "team-member-remove",
    "team-delete",
    "user-create",
    "user-deactivate",
    "user-roles",
    "user-reset",
    "repair-replace",
    "auth-login-failed",
    "auth-change-password",
)


@pytest.fixture(params=CASES)
def mutation(request: pytest.FixtureRequest, admin: Account, staff: Staff) -> Mutation:
    """Set up only through public HTTP interfaces, before taking the DB snapshot."""
    case = request.param
    client, actor = admin.client, str(admin.user.id)
    method, status, body = "POST", 200, {}
    if case.startswith("category-"):
        client, actor = staff.client, staff.user_id
        path, tables = f"{CATALOG}/product-categories", {"product_categories"}
        action = "product_category." + case.removeprefix("category-") + "d"
        if case == "category-create":
            body, status = {"code": "atomic", "name": "Atomic"}, 201
        else:
            category = post(client, path, code="atomic", name="Original")
            path += f"/{category['id']}"
            if case == "category-update":
                method, body = "PATCH", {"name": "Updated"}
            else:
                method, body, status = "DELETE", None, 204
    elif case.startswith("role-"):
        path = f"{API}/roles/{staff.role_id}"
        if case == "role-delete":
            method, body, status = "DELETE", None, 204
            action, tables = "role.deleted", {"roles", "role_permissions", "user_roles"}
        else:
            method, body = "PATCH", {"permissions": ["catalog.read"]}
            action, tables = "role.updated", {"role_permissions"}
    elif case == "department-create":
        path, body, status = f"{API}/departments", {"code": "atomic", "name": "Atomic"}, 201
        action, tables = "department.created", {"departments"}
    elif case.startswith("team-"):
        department = post(client, f"{API}/departments", code="atomic", name="Atomic")
        team = post(client, f"{API}/teams", department_id=department["id"], name="Atomic")
        path = f"{API}/teams/{team['id']}"
        assert client.put(f"{path}/members/{staff.user_id}", json={}).status_code == 200
        if case == "team-delete":
            method, body, status = "DELETE", None, 204
            action, tables = "team.deleted", {"teams", "team_members"}
        else:
            path += f"/members/{staff.user_id}"
            tables = {"team_members"}
            if case == "team-member-set":
                method, body, action = "PUT", {"is_lead": True}, "team.member_set"
            else:
                method, body, action = "DELETE", None, "team.member_removed"
    elif case.startswith("user-"):
        path = f"{API}/users/{staff.user_id}"
        if case == "user-create":
            path, status = f"{API}/users", 201
            body = {
                "username": "atomic",
                "full_name": "Atomic",
                "password": PASSWORD,
                "role_ids": [staff.role_id],
            }
            action, tables = "user.created", {"users", "user_roles"}
        elif case == "user-deactivate":
            method, body = "PATCH", {"is_active": False}
            action, tables = "user.updated", {"users", "auth_sessions"}
        elif case == "user-roles":
            method, body, path = "PUT", {"role_ids": []}, f"{path}/roles"
            action, tables = "user.roles_changed", {"user_roles"}
        else:
            path, body, status = (
                f"{path}/reset-password",
                {"new_password": "a replacement password"},
                204,
            )
            action, tables = "user.password_reset", {"users", "auth_sessions"}
    elif case == "repair-replace":
        client, actor = staff.client, staff.user_id
        items = [
            post(client, f"{CATALOG}/repair-item-types", code=c, name=c) for c in ("old", "new")
        ]
        service = post(client, f"{CATALOG}/repair-services", code="atomic", name="Atomic")
        path = f"{CATALOG}/repair-services/{service['id']}/item-types"
        assert client.put(path, json={"item_type_ids": [items[0]["id"]]}).status_code == 200
        method, body = "PUT", {"item_type_ids": [items[1]["id"]]}
        action, tables = "repair_service.item_types_set", {"repair_service_item_types"}
    elif case == "auth-login-failed":
        path, status, actor = f"{API}/auth/login", 401, staff.user_id
        body = {"username": "catalog.staff", "password": "wrong password"}
        action, tables = "auth.login_failed", {"users"}
    else:
        assert case == "auth-change-password"
        client, actor, path, status = (
            staff.client,
            staff.user_id,
            f"{API}/auth/change-password",
            204,
        )
        body = {"current_password": PASSWORD, "new_password": "a replacement password"}
        action, tables = "auth.password_changed", {"users"}
    return Mutation(client, method, path, body, status, action, tables, actor)


@pytest.mark.parametrize("failure", [None, "audit-write", "commit"])
def test_business_changes_and_audit_are_atomic(
    mutation: Mutation,
    failure: str | None,
    sm: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before = snapshot(sm)
    injected = []
    db_errors: list[IntegrityError] = []
    engine = sm.kw["bind"]
    original = audit.record

    def capture_error(context: ExceptionContext) -> None:
        assert isinstance(context.sqlalchemy_exception, IntegrityError)
        db_errors.append(context.sqlalchemy_exception)

    def broken_audit(*args: Any, **kwargs: Any) -> audit.AuditEvent:
        row = original(*args, **kwargs)
        row.action = None  # type: ignore[assignment]  # Trigger PostgreSQL's NOT NULL constraint.
        injected.append("audit-write")
        return row

    def broken_commit(session: Session) -> None:
        # Flush business data AND valid audit rows first, then fail in PostgreSQL.
        session.flush()
        injected.append("commit")
        session.add(audit.AuditEvent(action=None))
        session.flush()

    if failure == "audit-write":
        monkeypatch.setattr(audit, "record", broken_audit)
    if failure:
        event.listen(engine, "handle_error", capture_error)
    if failure == "commit":
        event.listen(sm, "before_commit", broken_commit)
    try:
        with TestClient(
            mutation.client.app,
            headers=mutation.client.headers,
            raise_server_exceptions=False,
        ) as client:
            response = client.request(mutation.method, mutation.path, json=mutation.body)
    finally:
        if failure == "commit":
            event.remove(sm, "before_commit", broken_commit)
        if failure:
            event.remove(engine, "handle_error", capture_error)

    after = snapshot(sm)
    if failure:
        # Catalog deletion translates a flush integrity error into its existing 409 contract.
        expected = (
            409
            if failure == "audit-write" and mutation.action == "product_category.deleted"
            else 500
        )
        assert response.status_code == expected, response.text
        assert len(response.headers.get_list("x-request-id")) == 1
        assert injected == [failure]
        [error] = db_errors
        assert error.orig.sqlstate == "23502"
        assert error.orig.diag.column_name == "action"
        assert after == before  # Includes old relationships, sessions, counts and audit rows.
    else:
        assert response.status_code == mutation.status, response.text
        assert {name for name in after if after[name] != before[name]} == mutation.tables | {
            "audit_events"
        }
        with sm() as session:
            old_ids = {row.id for row in before["audit_events"]}
            added = list(
                session.scalars(select(audit.AuditEvent).where(audit.AuditEvent.id.not_in(old_ids)))
            )
            assert len(added) == 1
            assert added[0].action == mutation.action
            assert str(added[0].actor_id) == mutation.actor_id
            assert added[0].entity_type == (
                "user" if mutation.action.startswith("auth.") else mutation.action.split(".")[0]
            )
            assert added[0].entity_id
            assert added[0].ip_address == "testclient"
            assert added[0].occurred_at.utcoffset() == timedelta(0)
