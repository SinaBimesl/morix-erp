from collections.abc import Callable, Iterator
from dataclasses import dataclass

import pytest
from argon2 import PasswordHasher
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core import db
from app.core.config import get_settings
from app.core.db import get_engine, get_sessionmaker
from app.main import create_app
from app.modules.users import security
from app.modules.users.models import Role, RolePermission, User
from tests.database import clean_engine

PASSWORD = "correct horse battery"

TEST_ENV = {
    "ENVIRONMENT": "test",
    "POSTGRES_HOST": "localhost",
    "POSTGRES_PORT": "5432",
    "POSTGRES_USER": "test_user",
    "POSTGRES_PASSWORD": "test_password",
    "POSTGRES_DB": "test_db",
}
OPTIONAL_ENV = (
    "DB_CONNECT_TIMEOUT",
    "DB_STATEMENT_TIMEOUT_MS",
    "MIGRATION_LOCK_TIMEOUT_MS",
    "AUTH_SESSION_HOURS",
    "AUTH_MAX_FAILED_LOGINS",
    "AUTH_LOCKOUT_MINUTES",
)


@pytest.fixture(autouse=True)
def test_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Isolate every test from the host environment and cached settings/engine."""
    for key in (*TEST_ENV, *OPTIONAL_ENV):
        monkeypatch.delenv(key, raising=False)
    for key, value in TEST_ENV.items():
        monkeypatch.setenv(key, value)
    _clear_caches()
    yield
    _clear_caches()


def _clear_caches() -> None:
    get_settings.cache_clear()
    get_sessionmaker.cache_clear()
    get_engine.cache_clear()


@pytest.fixture
def app() -> FastAPI:
    return create_app()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


# --- migrated database and signed-in users -------------------------------


@pytest.fixture
def sm(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    engine = clean_engine()
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(db, "get_sessionmaker", lambda: factory)
    # Cheap Argon2 parameters; production cost would make the suite slow.
    monkeypatch.setattr(
        security, "hasher", PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    )
    yield factory
    engine.dispose()


@dataclass
class Account:
    user: User
    client: TestClient
    token: str


MakeUser = Callable[..., User]
Login = Callable[[User], Account]


@pytest.fixture
def make_user(sm: sessionmaker[Session]) -> MakeUser:
    counter = iter(range(1, 10_000))

    def make(
        username: str | None = None,
        *,
        permissions: tuple[str, ...] = (),
        password: str = PASSWORD,
        **fields: object,
    ) -> User:
        with sm() as session, session.begin():
            n = next(counter)
            roles = []
            if permissions:
                roles = [
                    Role(
                        code=f"role-{n}",
                        name=f"Role {n}",
                        permission_rows=[RolePermission(permission=p) for p in permissions],
                    )
                ]
            user = User(
                username=username or f"user{n}",
                full_name=f"User {n}",
                password_hash=security.hash_password(password),
                roles=roles,
                **fields,
            )
            session.add(user)
        return user

    return make


@pytest.fixture
def login(client: TestClient) -> Login:
    def do(user: User, password: str = PASSWORD) -> Account:
        response = client.post(
            "/api/v1/auth/login", json={"username": user.username, "password": password}
        )
        assert response.status_code == 200, response.text
        token = response.json()["access_token"]
        signed_in = TestClient(client.app, headers={"Authorization": f"Bearer {token}"})
        return Account(user, signed_in, token)

    return do


@pytest.fixture
def admin(make_user: MakeUser, login: Login) -> Account:
    return login(make_user("admin", is_superuser=True))
