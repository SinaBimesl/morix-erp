"""Signed-in catalog clients and helpers to create rows through the API."""

from collections.abc import Callable
from typing import Any

import pytest

from app.modules.catalog.permissions import CATALOG_MANAGE, CATALOG_READ
from tests.conftest import Account, Login, MakeUser

API = "/api/v1/catalog"


@pytest.fixture
def manager(make_user: MakeUser, login: Login) -> Account:
    """Not a superuser: holds exactly the catalog permissions."""
    return login(make_user("cataloguer", permissions=(CATALOG_READ, CATALOG_MANAGE)))


@pytest.fixture
def reader(make_user: MakeUser, login: Login) -> Account:
    return login(make_user("viewer", permissions=(CATALOG_READ,)))


Create = Callable[..., dict[str, Any]]


@pytest.fixture
def create(manager: Account) -> Create:
    """POST a row to a catalog list and return the created body."""

    def do(path: str, **body: Any) -> dict[str, Any]:
        response = manager.client.post(f"{API}{path}", json=body)
        assert response.status_code == 201, response.text
        return response.json()

    return do


@pytest.fixture
def equipment_type(create: Create) -> dict[str, Any]:
    return create("/equipment-types", code="bench-grinder", name="Bench grinder")
