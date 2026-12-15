"""Deterministic overlapping requests on real PostgreSQL, without timing races."""

import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.core import audit
from app.modules.users.models import User
from tests.conftest import Account, Login, MakeUser


def wait_until_blocked_or_done(sm: sessionmaker[Session], request: Future[Any]) -> None:
    deadline = time.monotonic() + 10
    while not request.done():
        with sm() as session:
            waiting = session.scalar(
                text(
                    "SELECT EXISTS (SELECT 1 FROM pg_stat_activity "
                    "WHERE datname = current_database() AND cardinality(pg_blocking_pids(pid)) > 0)"
                )
            )
        if waiting:
            return
        assert time.monotonic() < deadline, "second request neither finished nor waited"
        time.sleep(0.02)


def overlapping(
    sm: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
    first: Callable[[], int],
    second: Callable[[], int],
    action: str,
) -> tuple[int, int]:
    """Pause request one after validation; run request two until finished or locked.

    Without serialization the second commits against stale invariants. With it,
    PostgreSQL reports a lock waiter; release one and let two recheck.
    """
    paused, release = threading.Event(), threading.Event()
    gate = threading.Lock()
    original = audit.record

    def pause(session: Session, event_action: str, **kwargs: Any) -> audit.AuditEvent:
        row = original(session, event_action, **kwargs)
        if event_action == action:
            with gate:
                is_first = not paused.is_set()
                if is_first:
                    paused.set()
            if is_first:
                assert release.wait(15), "test did not release first request"
        return row

    monkeypatch.setattr(audit, "record", pause)
    with ThreadPoolExecutor(max_workers=2) as pool:
        one = pool.submit(first)
        try:
            assert paused.wait(10), "first request never reached audit"
            two = pool.submit(second)
            wait_until_blocked_or_done(sm, two)
        finally:
            release.set()
        return one.result(timeout=10), two.result(timeout=10)


@pytest.mark.parametrize("mode", ["demote", "deactivate"])
def test_last_active_superuser_survives_overlapping_changes(
    sm: sessionmaker[Session],
    make_user: MakeUser,
    login: Login,
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
) -> None:
    a, b = [login(make_user(is_superuser=True)) for _ in range(2)]
    if mode == "demote":
        targets, body, expected = (a.user.id, b.user.id), {"is_superuser": False}, (200, 409)
    else:
        targets, body, expected = (b.user.id, a.user.id), {"is_active": False}, (200, 401)
    statuses = overlapping(
        sm,
        monkeypatch,
        lambda: a.client.patch(f"/api/v1/users/{targets[0]}", json=body).status_code,
        lambda: b.client.patch(f"/api/v1/users/{targets[1]}", json=body).status_code,
        "user.updated",
    )
    assert statuses == expected
    with sm() as session:
        survivors = session.scalars(select(User).where(User.is_active, User.is_superuser)).all()
        assert len(survivors) == 1


@pytest.mark.parametrize(
    "resource",
    [
        "departments",
        "catalog/product-categories",
        "catalog/repair-item-types",
        "catalog/repair-services",
        "catalog/equipment-types",
        "catalog/maintenance-tasks",
        "catalog/supplies",
        "catalog/contact-channels",
    ],
)
def test_overlapping_parent_updates_cannot_create_cycles(
    admin: Account,
    sm: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
    resource: str,
) -> None:
    client, path = admin.client, f"/api/v1/{resource}"
    extra = {}
    if resource.endswith("maintenance-tasks"):
        equipment = client.post(
            "/api/v1/catalog/equipment-types", json={"code": "eq", "name": "Eq"}
        )
        assert equipment.status_code == 201
        extra = {"equipment_type_id": equipment.json()["id"]}
    ids = []
    for code in ("aa", "bb"):
        row = client.post(path, json={"code": code, "name": code, **extra})
        assert row.status_code == 201
        ids.append(row.json()["id"])
    action = {
        "departments": "department",
        "catalog/product-categories": "product_category",
        "catalog/repair-item-types": "repair_item_type",
        "catalog/repair-services": "repair_service",
        "catalog/equipment-types": "equipment_type",
        "catalog/maintenance-tasks": "maintenance_task",
        "catalog/supplies": "supply",
        "catalog/contact-channels": "contact_channel",
    }[resource]
    assert overlapping(
        sm,
        monkeypatch,
        lambda: client.patch(f"{path}/{ids[0]}", json={"parent_id": ids[1]}).status_code,
        lambda: client.patch(f"{path}/{ids[1]}", json={"parent_id": ids[0]}).status_code,
        f"{action}.updated",
    ) == (200, 422)
    assert client.get(f"{path}/{ids[0]}").json()["parent_id"] == ids[1]
    assert client.get(f"{path}/{ids[1]}").json()["parent_id"] is None


@pytest.mark.parametrize("mode", ["role", "password", "login-during-reset"])
def test_authorization_and_login_wait_for_security_changes(
    admin: Account,
    make_user: MakeUser,
    login: Login,
    sm: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
) -> None:
    account = login(make_user(permissions=("catalog.read", "catalog.manage")))
    if mode == "role":
        path, method, body, action, expected = (
            f"/api/v1/roles/{account.user.roles[0].id}",
            "PATCH",
            {"permissions": []},
            "role.updated",
            (200, 403),
        )
    else:
        path, method, body, action, expected = (
            f"/api/v1/users/{account.user.id}/reset-password",
            "POST",
            {"new_password": "replacement password"},
            "user.password_reset",
            (204, 401),
        )

    def second() -> int:
        if mode == "login-during-reset":
            from tests.conftest import PASSWORD

            return account.client.post(
                "/api/v1/auth/login",
                json={
                    "username": account.user.username,
                    "password": PASSWORD,
                },
            ).status_code
        return account.client.post(
            "/api/v1/catalog/product-categories",
            json={
                "code": "revoked",
                "name": "Revoked",
            },
        ).status_code

    assert (
        overlapping(
            sm,
            monkeypatch,
            lambda: admin.client.request(method, path, json=body).status_code,
            second,
            action,
        )
        == expected
    )
    assert admin.client.get("/api/v1/catalog/product-categories").json() == []
