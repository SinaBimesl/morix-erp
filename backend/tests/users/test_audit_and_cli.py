import io
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from app.core.db import utcnow
from app.modules.users import cli
from app.modules.users.models import AuthSession
from app.modules.users.permissions import AUDIT_READ
from tests.conftest import PASSWORD, Account, Login, MakeUser

AUDIT = "/api/v1/audit-events"


def test_actions_are_audited(admin: Account) -> None:
    created = admin.client.post(
        "/api/v1/users", json={"username": "worker", "full_name": "W", "password": "x" * 12}
    ).json()

    events = admin.client.get(AUDIT).json()
    assert [e["action"] for e in events["items"]][:2] == ["user.created", "auth.login"]
    first = events["items"][0]
    assert first["actor_id"] == str(admin.user.id)
    assert first["entity_id"] == created["id"]
    assert "password" not in str(first["details"]).lower()

    filtered = admin.client.get(AUDIT, params={"action": "auth.login"}).json()
    assert filtered["total"] == 1


def test_audit_filters_need_timezone_and_permission(
    admin: Account, make_user: MakeUser, login: Login
) -> None:
    assert admin.client.get(AUDIT, params={"since": "2026-01-01T00:00:00"}).status_code == 422
    since = admin.client.get(AUDIT, params={"since": "2026-01-01T00:00:00Z"})
    assert since.status_code == 200
    assert login(make_user()).client.get(AUDIT).status_code == 403
    assert login(make_user(permissions=(AUDIT_READ,))).client.get(AUDIT).status_code == 200


def test_cli_creates_superuser(
    sm: sessionmaker[Session],
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(PASSWORD + "\n"))

    code = cli.main(["create-superuser", "--username", "Owner", "--full-name", "Shop Owner"])

    assert code == 0
    assert "Created superuser owner" in capsys.readouterr().out
    me = client.post("/api/v1/auth/login", json={"username": "owner", "password": PASSWORD})
    assert me.json()["user"]["is_superuser"] is True


@pytest.mark.parametrize(
    ("username", "password", "error"),
    [
        ("owner", "short", "at least 12"),
        ("x", PASSWORD, "pattern"),
        ("ownerowner12", "OWNEROWNER12", "must not equal"),
    ],
)
def test_cli_rejects_invalid_input(
    sm: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    username: str,
    password: str,
    error: str,
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(password + "\n"))

    assert cli.main(["create-superuser", "--username", username, "--full-name", "X"]) == 1
    assert error in capsys.readouterr().err


def test_cli_refuses_duplicate(
    sm: sessionmaker[Session],
    make_user: MakeUser,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    make_user("owner")
    monkeypatch.setattr("sys.stdin", io.StringIO(PASSWORD + "\n"))

    assert cli.main(["create-superuser", "--username", "owner", "--full-name", "X"]) == 1
    assert "already exists" in capsys.readouterr().err


def test_cli_prunes_old_sessions(
    sm: sessionmaker[Session],
    make_user: MakeUser,
    login: Login,
    capsys: pytest.CaptureFixture[str],
) -> None:
    old, current, recent_logout = (login(make_user()) for _ in range(3))
    now = utcnow()
    with sm() as session, session.begin():
        rows = {s.user_id: s for s in session.scalars(select(AuthSession))}
        rows[old.user.id].expires_at = now - timedelta(days=31)
        rows[recent_logout.user.id].revoked_at = now - timedelta(days=1)

    assert cli.main(["prune-sessions"]) == 0

    assert "Deleted 1 sessions" in capsys.readouterr().out
    with sm() as session:
        remaining = set(session.scalars(select(AuthSession.user_id)))
    assert remaining == {current.user.id, recent_logout.user.id}


def test_cli_prune_audit_needs_an_explicit_positive_age(
    sm: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    # Retention is a business decision (Q18): there is no default.
    for argv in (["prune-audit"], ["prune-audit", "--older-than-days", "0"]):
        with pytest.raises(SystemExit) as exc:
            cli.main(argv)
        assert exc.value.code == 2
    capsys.readouterr()


def test_cli_prune_audit_deletes_only_older_events_and_records_itself(
    sm: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    now = utcnow()
    with sm() as session, session.begin():
        session.add_all(
            [
                AuditEvent(action="old", occurred_at=now - timedelta(days=91)),
                AuditEvent(action="recent", occurred_at=now - timedelta(days=89)),
            ]
        )

    assert cli.main(["prune-audit", "--older-than-days", "90"]) == 0
    assert "Deleted 1 audit events" in capsys.readouterr().out

    with sm() as session:
        events = {e.action: e for e in session.scalars(select(AuditEvent))}
    assert set(events) == {"recent", "audit.pruned"}
    assert events["audit.pruned"].details["deleted"] == 1
    assert events["audit.pruned"].details["older_than_days"] == 90


def test_seed_roles_are_audited_editable_and_idempotent(admin: Account) -> None:
    assert cli.main(["seed-roles"]) == 0
    client = admin.client
    roles = {role["code"]: role for role in client.get("/api/v1/roles").json()}
    assert {"workshop-manager", "technician", "sales", "accounting"} <= roles.keys()
    assert "warranty.review" in roles["workshop-manager"]["permissions"]
    assert "finance.manage" in roles["accounting"]["permissions"]
    assert "roles.manage" not in roles["workshop-manager"]["permissions"]
    sales = f"/api/v1/roles/{roles['sales']['id']}"
    edited = client.patch(sales, json={"name": "Sales staff", "permissions": ["sales.read"]})
    assert edited.status_code == 200, edited.text
    assert cli.main(["seed-roles"]) == 0
    assert client.get(sales).json() == edited.json()
    events = client.get(AUDIT, params={"action": "role.created"}).json()["items"]
    assert {event["details"]["code"] for event in events} == {
        "workshop-manager",
        "technician",
        "sales",
        "accounting",
    }
