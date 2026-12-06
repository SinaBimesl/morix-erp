"""Client IPs behind a reverse proxy.

Uvicorn, which serves the app, applies ProxyHeadersMiddleware with the trusted
addresses from FORWARDED_ALLOW_IPS (default: loopback only). `client_ip()`
reads `request.client`, which that middleware rewrites only for trusted peers.
These tests run the same middleware around the app. TestClient's peer address
is the literal "testclient".
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.core.audit import AuditEvent
from app.main import create_app
from app.modules.users.models import AuthSession
from tests.conftest import PASSWORD, MakeUser


def _login_ip(sm: sessionmaker[Session], trusted: str, forwarded_for: str) -> tuple[str, str]:
    app = ProxyHeadersMiddleware(create_app(), trusted_hosts=trusted)
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "staff", "password": PASSWORD},
            headers={"X-Forwarded-For": forwarded_for},
        )
    assert response.status_code == 200, response.text
    with sm() as session:
        session_ip = session.scalars(select(AuthSession.ip_address)).one()
        audit_ip = session.scalars(
            select(AuditEvent.ip_address).where(AuditEvent.action == "auth.login")
        ).one()
    return session_ip, audit_ip


@pytest.fixture(autouse=True)
def staff(make_user: MakeUser) -> None:
    make_user("staff")


def test_forwarded_address_is_used_when_the_proxy_is_trusted(sm: sessionmaker[Session]) -> None:
    assert _login_ip(sm, "testclient", "203.0.113.7") == ("203.0.113.7", "203.0.113.7")


def test_forwarded_header_is_ignored_from_an_untrusted_peer(sm: sessionmaker[Session]) -> None:
    # The default setting: a client cannot spoof its address with the header.
    assert _login_ip(sm, "127.0.0.1,::1", "203.0.113.7") == ("testclient", "testclient")


def test_client_cannot_prepend_a_fake_address(sm: sessionmaker[Session]) -> None:
    # The proxy appends the real peer; anything the client sent comes first.
    assert _login_ip(sm, "testclient", "198.51.100.1, 203.0.113.7")[0] == "203.0.113.7"
