"""Behaviour that only real PostgreSQL can show: timeouts and row locks.

Skipped unless TEST_DATABASE_URL points at a PostgreSQL database (see
tests/database.py).
"""

import subprocess
import sys
import threading
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from app.core.config import get_settings
from app.core.db import get_engine
from app.modules.users.models import User
from tests.conftest import MakeUser
from tests.database import ALEMBIC_INI, migrated_engine, postgres_url, requires_postgres

pytestmark = requires_postgres()


@pytest.fixture
def app_settings_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Point Settings (POSTGRES_*) at the test database, so the app's own engine is used."""
    url = make_url(postgres_url() or "")
    monkeypatch.setenv("POSTGRES_HOST", url.host or "localhost")
    monkeypatch.setenv("POSTGRES_PORT", str(url.port or 5432))
    monkeypatch.setenv("POSTGRES_USER", url.username or "postgres")
    monkeypatch.setenv("POSTGRES_PASSWORD", url.password or "unused")
    monkeypatch.setenv("POSTGRES_DB", url.database or "")
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_engine().dispose()


# --- timeouts ---------------------------------------------------------------


@pytest.mark.usefixtures("app_settings_env")
def test_app_connections_cancel_long_queries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_STATEMENT_TIMEOUT_MS", "300")
    get_settings.cache_clear()
    with get_engine().connect() as connection:
        assert connection.execute(text("SHOW statement_timeout")).scalar() == "300ms"
        with pytest.raises(OperationalError, match="statement timeout"):
            connection.execute(text("SELECT pg_sleep(3)"))


@pytest.mark.usefixtures("app_settings_env")
def test_migration_connections_have_lock_timeout_and_no_statement_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MIGRATION_LOCK_TIMEOUT_MS", "400")
    settings = get_settings()
    engine = create_engine(settings.database_url, connect_args=settings.migration_connect_args)
    with engine.connect() as connection:
        assert connection.execute(text("SHOW lock_timeout")).scalar() == "400ms"
        assert connection.execute(text("SHOW statement_timeout")).scalar() == "0"
    engine.dispose()


@pytest.mark.usefixtures("app_settings_env")
def test_migration_fails_instead_of_waiting_for_a_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    """The real `alembic upgrade` gives up after MIGRATION_LOCK_TIMEOUT_MS."""
    monkeypatch.setenv("MIGRATION_LOCK_TIMEOUT_MS", "500")
    engine = migrated_engine()
    with engine.connect() as holder:
        # A long transaction holding the lock every migration needs.
        holder.execute(text("LOCK TABLE alembic_version IN ACCESS EXCLUSIVE MODE"))
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "-c", str(ALEMBIC_INI), "upgrade", "head"],
            capture_output=True,
            text=True,
            timeout=30,  # without a lock timeout this would hang until here
            check=False,
        )
        holder.rollback()
    engine.dispose()
    assert result.returncode != 0
    assert "lock timeout" in result.stderr


# --- concurrent logins --------------------------------------------------------


def _concurrent_wrong_logins(client: TestClient, username: str, attempts: int) -> list[int]:
    barrier = threading.Barrier(attempts)

    def attempt(_: int) -> int:
        with TestClient(client.app) as own:
            barrier.wait()
            response = own.post(
                "/api/v1/auth/login", json={"username": username, "password": "wrong password!"}
            )
            return response.status_code

    with ThreadPoolExecutor(max_workers=attempts) as pool:
        return list(pool.map(attempt, range(attempts)))


def _failure_reasons(session: Session, user: User) -> Counter[str]:
    events = session.scalars(
        select(AuditEvent).where(
            AuditEvent.entity_id == str(user.id), AuditEvent.action == "auth.login_failed"
        )
    )
    return Counter(event.details["reason"] for event in events)


def test_concurrent_failures_are_all_counted(
    monkeypatch: pytest.MonkeyPatch,
    sm: sessionmaker[Session],
    make_user: MakeUser,
    client: TestClient,
) -> None:
    monkeypatch.setenv("AUTH_MAX_FAILED_LOGINS", "100")
    get_settings.cache_clear()
    user = make_user("target")

    statuses = _concurrent_wrong_logins(client, "target", 8)

    assert statuses == [401] * 8
    with sm() as session:
        # Without the row lock, concurrent updates overwrite each other.
        assert session.get(User, user.id).failed_login_count == 8
        assert _failure_reasons(session, user) == {"bad_password": 8}


def test_concurrent_failures_lock_the_account_exactly_once(
    monkeypatch: pytest.MonkeyPatch,
    sm: sessionmaker[Session],
    make_user: MakeUser,
    client: TestClient,
) -> None:
    monkeypatch.setenv("AUTH_MAX_FAILED_LOGINS", "5")
    get_settings.cache_clear()
    user = make_user("target")

    _concurrent_wrong_logins(client, "target", 8)

    with sm() as session:
        stored = session.get(User, user.id)
        assert stored.locked_until is not None
        assert _failure_reasons(session, user) == {"bad_password": 5, "locked": 3}
        locks = session.scalars(
            select(AuditEvent).where(
                AuditEvent.entity_id == str(user.id), AuditEvent.action == "auth.account_locked"
            )
        ).all()
        assert len(locks) == 1
