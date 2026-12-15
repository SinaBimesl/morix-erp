"""Behaviour every catalog list shares, checked on each list."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from tests.catalog.conftest import API, Create
from tests.conftest import Account, Login, MakeUser


@dataclass(frozen=True)
class CatalogList:
    path: str
    entity: str
    # Extra fields a create body needs, given the `create` helper.
    extra: Callable[[Create], dict[str, Any]] = lambda create: {}


def _with_equipment_type(create: Create) -> dict[str, Any]:
    return {"equipment_type_id": create("/equipment-types", code="press", name="Press")["id"]}


LISTS = [
    CatalogList("/product-categories", "product_category"),
    CatalogList("/repair-item-types", "repair_item_type"),
    CatalogList("/repair-services", "repair_service"),
    CatalogList("/equipment-types", "equipment_type"),
    CatalogList("/maintenance-tasks", "maintenance_task", _with_equipment_type),
    CatalogList("/supplies", "supply"),
    CatalogList("/contact-channels", "contact_channel"),
    CatalogList("/warranty-categories", "warranty_category"),
]
by_path = pytest.mark.parametrize("lst", LISTS, ids=[lst.path.strip("/") for lst in LISTS])


def _audit_actions(sm: sessionmaker[Session], entity_id: str) -> list[str]:
    with sm() as session:
        return list(
            session.scalars(
                select(AuditEvent.action)
                .where(AuditEvent.entity_id == entity_id)
                .order_by(AuditEvent.occurred_at)
            )
        )


@by_path
def test_create_read_update_deactivate_delete(
    lst: CatalogList, manager: Account, create: Create, sm: sessionmaker[Session]
) -> None:
    client, url = manager.client, f"{API}{lst.path}"
    extra = lst.extra(create)
    row = create(lst.path, code="Item-One", name=" Item one ", name_fa="یک", **extra)
    assert row["code"] == "item-one"  # codes are normalised
    assert row["name"] == "Item one"
    assert row["name_fa"] == "یک"
    assert row["parent_id"] is None
    assert row["sort_order"] == 0
    assert row["is_active"] is True

    assert client.get(f"{url}/{row['id']}").json() == row
    assert row["id"] in [r["id"] for r in client.get(url).json()]

    response = client.patch(f"{url}/{row['id']}", json={"name": "Renamed", "sort_order": 3})
    assert response.status_code == 200, response.text
    assert response.json()["name"] == "Renamed"
    assert response.json()["sort_order"] == 3

    client.patch(f"{url}/{row['id']}", json={"is_active": False})
    assert row["id"] not in [r["id"] for r in client.get(url).json()]
    listed = client.get(url, params={"include_inactive": True}).json()
    assert row["id"] in [r["id"] for r in listed]

    assert client.delete(f"{url}/{row['id']}").status_code == 204
    assert client.get(f"{url}/{row['id']}").status_code == 404

    entity = lst.entity
    assert _audit_actions(sm, row["id"]) == [
        f"{entity}.created",
        f"{entity}.updated",
        f"{entity}.updated",
        f"{entity}.deleted",
    ]


@by_path
def test_list_is_ordered_by_sort_order_then_code(
    lst: CatalogList, manager: Account, create: Create
) -> None:
    extra = lst.extra(create)
    create(lst.path, code="zz-first", name="Z", sort_order=0, **extra)
    create(lst.path, code="aa-second", name="A", sort_order=5, **extra)
    create(lst.path, code="bb-first", name="B", sort_order=0, **extra)
    codes = [r["code"] for r in manager.client.get(f"{API}{lst.path}").json()]
    mine = [c for c in codes if c in {"zz-first", "aa-second", "bb-first"}]
    assert mine == ["bb-first", "zz-first", "aa-second"]


@by_path
def test_list_keeps_each_subtree_together_with_ordered_siblings(
    lst: CatalogList, manager: Account, create: Create
) -> None:
    extra = lst.extra(create)
    later = create(lst.path, code="zz-root", name="Later root", sort_order=20, **extra)
    first = create(lst.path, code="bb-root", name="First root", sort_order=10, **extra)
    last = create(lst.path, code="aa-root", name="Last root", sort_order=30, **extra)
    child = create(
        lst.path, code="zz-child", name="Child", parent_id=first["id"], sort_order=5, **extra
    )
    create(lst.path, code="aa-child", name="Child", parent_id=first["id"], sort_order=5, **extra)
    create(lst.path, code="first-child", name="Child", parent_id=first["id"], sort_order=0, **extra)
    create(
        lst.path,
        code="deep-child",
        name="Grandchild",
        parent_id=child["id"],
        sort_order=100,
        **extra,
    )
    create(lst.path, code="early-code", name="Child", parent_id=later["id"], sort_order=0, **extra)

    response = manager.client.get(f"{API}{lst.path}")
    assert response.status_code == 200
    # Flat response and parent references are unchanged; ordering is depth-first.
    rows = response.json()
    assert [row["code"] for row in rows] == [
        "bb-root",
        "first-child",
        "aa-child",
        "zz-child",
        "deep-child",
        "zz-root",
        "early-code",
        "aa-root",
    ]
    assert next(row for row in rows if row["code"] == "deep-child")["parent_id"] == child["id"]
    assert rows[-1]["id"] == last["id"]


@by_path
def test_inactive_ancestors_do_not_hide_or_reparent_active_descendants(
    lst: CatalogList, manager: Account, create: Create
) -> None:
    extra = lst.extra(create)
    root = create(lst.path, code="hidden-root", name="Root", sort_order=10, **extra)
    child = create(lst.path, code="hidden-child", name="Child", parent_id=root["id"], **extra)
    create(lst.path, code="leaf", name="Leaf", parent_id=child["id"], sort_order=100, **extra)
    create(lst.path, code="sibling", name="Sibling", parent_id=root["id"], sort_order=1, **extra)
    create(lst.path, code="other-root", name="Other root", sort_order=20, **extra)
    url = f"{API}{lst.path}"
    for row in (root, child):
        assert (
            manager.client.patch(f"{url}/{row['id']}", json={"is_active": False}).status_code == 200
        )

    visible = manager.client.get(url).json()
    assert [row["code"] for row in visible] == ["leaf", "sibling", "other-root"]
    assert visible[0]["parent_id"] == child["id"]
    assert visible[1]["parent_id"] == root["id"]
    all_rows = manager.client.get(url, params={"include_inactive": True}).json()
    assert [row["code"] for row in all_rows] == [
        "hidden-root",
        "hidden-child",
        "leaf",
        "sibling",
        "other-root",
    ]
    assert [row for row in all_rows if row["is_active"]] == visible


@by_path
def test_duplicate_code_is_a_conflict(lst: CatalogList, manager: Account, create: Create) -> None:
    extra = lst.extra(create)
    create(lst.path, code="dup", name="First", **extra)
    response = manager.client.post(f"{API}{lst.path}", json={"code": "DUP", "name": "B", **extra})
    assert response.status_code == 409


@by_path
def test_parent_must_exist_and_cycles_are_rejected(
    lst: CatalogList, manager: Account, create: Create
) -> None:
    client, url = manager.client, f"{API}{lst.path}"
    extra = lst.extra(create)
    unknown = "00000000-0000-0000-0000-000000000000"
    response = client.post(url, json={"code": "orphan", "name": "O", "parent_id": unknown, **extra})
    assert response.status_code == 422

    top = create(lst.path, code="top", name="Top", **extra)
    child = create(lst.path, code="child", name="Child", parent_id=top["id"], **extra)
    assert child["parent_id"] == top["id"]
    for parent in (top["id"], child["id"]):
        response = client.patch(f"{url}/{top['id']}", json={"parent_id": parent})
        assert response.status_code == 422
        assert "own ancestor" in response.json()["detail"]
    # Moving the child to the top level is fine.
    response = client.patch(f"{url}/{child['id']}", json={"parent_id": None})
    assert response.status_code == 200
    assert response.json()["parent_id"] is None


@by_path
def test_a_row_with_children_cannot_be_deleted(
    lst: CatalogList, manager: Account, create: Create
) -> None:
    extra = lst.extra(create)
    top = create(lst.path, code="top", name="Top", **extra)
    create(lst.path, code="child", name="Child", parent_id=top["id"], **extra)
    response = manager.client.delete(f"{API}{lst.path}/{top['id']}")
    assert response.status_code == 409
    assert "deactivate it instead" in response.json()["detail"]


@by_path
@pytest.mark.parametrize(
    "body",
    [
        {"code": "Bad Code!", "name": "X"},  # invalid code
        {"code": "x", "name": "X"},  # code too short
        {"code": "ok-code", "name": "   "},  # empty name
        {"code": "ok-code", "name": "X", "sort_order": -1},
        {"code": "ok-code", "name": "X", "unknown_field": 1},
    ],
)
def test_invalid_create_bodies_are_rejected(
    lst: CatalogList, body: dict[str, Any], manager: Account, create: Create
) -> None:
    response = manager.client.post(f"{API}{lst.path}", json={**body, **lst.extra(create)})
    assert response.status_code == 422


@by_path
def test_code_never_changes_and_required_fields_cannot_be_cleared(
    lst: CatalogList, manager: Account, create: Create
) -> None:
    row = create(lst.path, code="fixed", name="Fixed", **lst.extra(create))
    url = f"{API}{lst.path}/{row['id']}"
    assert manager.client.patch(url, json={"code": "changed"}).status_code == 422
    for field in ("name", "sort_order", "is_active"):
        assert manager.client.patch(url, json={field: None}).status_code == 422
    # Optional fields can be cleared.
    response = manager.client.patch(url, json={"name_fa": None})
    assert response.status_code == 200
    assert response.json()["name_fa"] is None


@by_path
def test_missing_rows_are_404(lst: CatalogList, manager: Account) -> None:
    url = f"{API}{lst.path}/00000000-0000-0000-0000-000000000000"
    assert manager.client.get(url).status_code == 404
    assert manager.client.patch(url, json={"name": "X"}).status_code == 404
    assert manager.client.delete(url).status_code == 404


@by_path
def test_reading_and_managing_need_permissions(
    lst: CatalogList, reader: Account, make_user: MakeUser, login: Login
) -> None:
    url = f"{API}{lst.path}"
    assert reader.client.get(url).status_code == 200
    assert reader.client.post(url, json={"code": "nope", "name": "No"}).status_code == 403

    nobody = login(make_user("nobody"))
    assert nobody.client.get(url).status_code == 403
