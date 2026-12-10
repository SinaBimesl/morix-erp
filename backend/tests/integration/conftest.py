from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.db import Base
from tests.conftest import PASSWORD, Account

API = "/api/v1"
CATALOG = f"{API}/catalog"


def post(client: TestClient, path: str, **body: Any) -> dict[str, Any]:
    response = client.post(path, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def snapshot(sm: sessionmaker[Session]) -> dict[str, list[Any]]:
    """Independent committed view, including every module and join table."""
    with sm() as session:
        return {
            table.name: list(session.execute(select(table).order_by(*table.primary_key.columns)))
            for table in Base.metadata.sorted_tables
        }


@dataclass
class Staff:
    client: TestClient
    user_id: str
    role_id: str
    token: str


@pytest.fixture
def staff(admin: Account) -> Iterator[Staff]:
    """Provision through User Manager's API; use its token in other modules."""
    role = post(
        admin.client,
        f"{API}/roles",
        code="catalog-staff",
        name="Catalog staff",
        permissions=["catalog.read", "catalog.manage"],
    )
    user = post(
        admin.client,
        f"{API}/users",
        username="catalog.staff",
        full_name="Catalog Staff",
        password=PASSWORD,
        must_change_password=False,
        role_ids=[role["id"]],
    )
    response = admin.client.post(
        f"{API}/auth/login", json={"username": user["username"], "password": PASSWORD}
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    with TestClient(admin.client.app, headers={"Authorization": f"Bearer {token}"}) as client:
        yield Staff(client, user["id"], role["id"], token)
