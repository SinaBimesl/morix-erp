import io
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core import audit
from app.core.audit import AuditEvent
from app.core.db import utcnow
from app.modules.users import cli
from app.modules.users.models import AuthSession
from tests.conftest import Account, Login, MakeUser


def test_cli_validation_does_not_echo_password(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    secret = "tinysecret"
    monkeypatch.setattr("sys.stdin", io.StringIO(secret + "\n"))
    assert cli.main(["create-superuser", "--username", "owner", "--full-name", "Owner"]) == 1
    output = capsys.readouterr().err
    assert "at least 12" in output
    assert secret not in output


def test_user_creation_rejects_password_equal_to_normalized_username(admin: Account) -> None:
    response = admin.client.post(
        "/api/v1/users",
        json={"username": "Predictable.Name", "full_name": "Test", "password": "PREDICTABLE.NAME"},
    )
    assert response.status_code == 422


def test_login_username_has_storage_bound_and_creates_no_oversized_audit(
    client: TestClient, sm: sessionmaker[Session]
) -> None:
    response = client.post("/api/v1/auth/login", json={"username": "x" * 65, "password": "wrong"})
    assert response.status_code == 422
    with sm() as session:
        assert session.scalars(select(AuditEvent)).all() == []


def test_session_pruning_is_audited_atomically(
    sm: sessionmaker[Session], make_user: MakeUser, login: Login, monkeypatch: pytest.MonkeyPatch
) -> None:
    account = login(make_user())
    with sm() as session, session.begin():
        row = session.scalars(select(AuthSession)).one()
        row.expires_at = utcnow() - timedelta(days=31)
    assert cli.prune_sessions(30) == 1
    with sm() as session:
        event = session.scalars(
            select(AuditEvent).where(AuditEvent.action == "auth.sessions_pruned")
        ).one()
        assert event.actor_id is None
        assert event.details["deleted"] == 1
        assert event.details["older_than_days"] == 30
        assert event.details["via"] == "cli"
    assert account.client.get("/api/v1/auth/me").status_code == 401
    with sm() as session, session.begin():
        row = AuthSession(
            user_id=account.user.id, token_hash="a" * 64, expires_at=utcnow() - timedelta(days=31)
        )
        session.add(row)
        session.flush()
        row_id = row.id

    def fail_audit(*args: object, **kwargs: object) -> None:
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(audit, "record", fail_audit)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        cli.prune_sessions(30)
    with sm() as session:
        assert session.get(AuthSession, row_id) is not None
