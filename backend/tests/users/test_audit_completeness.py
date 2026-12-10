"""Every registered HTTP mutation has a persisted, correctly attributed event."""

import json
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.audit import AuditEvent
from tests.conftest import PASSWORD, Account
from tests.test_route_protection import api_routes


def test_every_mutating_operation_records_a_safe_audit_event(
    admin: Account, sm: sessionmaker[Session]
) -> None:
    seen = set()
    client = admin.client
    actor = str(admin.user.id)

    def call(
        method: str,
        template: str,
        action: str,
        entity: str,
        *,
        path: str | None = None,
        body: dict[str, Any] | None = None,
        status: int = 200,
        entity_id: str | None = None,
    ) -> dict[str, Any]:
        with sm() as session:
            old = set(session.scalars(select(AuditEvent.id)))
        response = client.request(method, path or template, json=body)
        assert response.status_code == status, response.text
        data = response.json() if response.content else {}
        with sm() as session:
            events = session.scalars(select(AuditEvent).where(AuditEvent.id.not_in(old))).all()
        assert len(events) == 1, (method, template)
        [event] = events
        assert (event.action, str(event.actor_id), event.entity_type, event.entity_id) == (
            action,
            actor,
            entity,
            entity_id or data["id"],
        )
        assert event.ip_address == "testclient"
        seen.add((method, template))
        return data

    prefix = "/api/v1"
    role = call(
        "POST",
        f"{prefix}/roles",
        "role.created",
        "role",
        status=201,
        body={"code": "audited", "name": "Audited", "permissions": ["catalog.read"]},
    )
    call(
        "PATCH",
        f"{prefix}/roles/{{role_id}}",
        "role.updated",
        "role",
        path=f"{prefix}/roles/{role['id']}",
        body={"name": "Renamed"},
    )
    dept = call(
        "POST",
        f"{prefix}/departments",
        "department.created",
        "department",
        status=201,
        body={"code": "audited", "name": "Audited"},
    )
    team = call(
        "POST",
        f"{prefix}/teams",
        "team.created",
        "team",
        status=201,
        body={"department_id": dept["id"], "name": "Audited"},
    )
    user = call(
        "POST",
        f"{prefix}/users",
        "user.created",
        "user",
        status=201,
        body={
            "username": "audited.staff",
            "full_name": "Audited",
            "password": PASSWORD,
            "department_id": dept["id"],
            "must_change_password": False,
        },
    )
    for method, suffix, action, body, status in (
        ("PATCH", "", "user.updated", {"full_name": "Renamed", "department_id": None}, 200),
        ("PUT", "/roles", "user.roles_changed", {"role_ids": [role["id"]]}, 200),
        ("POST", "/unlock", "user.unlocked", None, 200),
        (
            "POST",
            "/reset-password",
            "user.password_reset",
            {"new_password": "replacement password", "must_change_password": False},
            204,
        ),
    ):
        call(
            method,
            f"{prefix}/users/{{user_id}}{suffix}",
            action,
            "user",
            path=f"{prefix}/users/{user['id']}{suffix}",
            body=body,
            status=status,
            entity_id=user["id"],
        )
    member_path = f"{prefix}/teams/{team['id']}/members/{user['id']}"
    member_template = f"{prefix}/teams/{{team_id}}/members/{{user_id}}"
    call(
        "PUT", member_template, "team.member_set", "team", path=member_path, body={"is_lead": True}
    )
    call("DELETE", member_template, "team.member_removed", "team", path=member_path)
    for resource, row, entity in (("teams", team, "team"), ("departments", dept, "department")):
        template = f"{prefix}/{resource}/{{{entity}_id}}"
        path = f"{prefix}/{resource}/{row['id']}"
        call("PATCH", template, f"{entity}.updated", entity, path=path, body={"name": "Renamed"})
        call(
            "DELETE",
            template,
            f"{entity}.deleted",
            entity,
            path=path,
            status=204,
            entity_id=row["id"],
        )

    catalog = (
        ("product-categories", "product_category"),
        ("repair-item-types", "repair_item_type"),
        ("repair-services", "repair_service"),
        ("equipment-types", "equipment_type"),
        ("maintenance-tasks", "maintenance_task"),
        ("supplies", "supply"),
        ("contact-channels", "contact_channel"),
    )
    rows = {}
    for resource, entity in catalog:
        path = f"{prefix}/catalog/{resource}"
        extra = (
            {"equipment_type_id": rows["equipment-types"]["id"]}
            if resource == "maintenance-tasks"
            else {}
        )
        rows[resource] = call(
            "POST",
            path,
            f"{entity}.created",
            entity,
            status=201,
            body={"code": "audited", "name": "Audited", **extra},
        )
        call(
            "PATCH",
            f"{path}/{{row_id}}",
            f"{entity}.updated",
            entity,
            path=f"{path}/{rows[resource]['id']}",
            body={"name": "Renamed"},
        )
    service = rows["repair-services"]["id"]
    call(
        "PUT",
        f"{prefix}/catalog/repair-services/{{service_id}}/item-types",
        "repair_service.item_types_set",
        "repair_service",
        path=f"{prefix}/catalog/repair-services/{service}/item-types",
        body={"item_type_ids": [rows["repair-item-types"]["id"]]},
    )
    for resource in (
        "maintenance-tasks",
        "supplies",
        "repair-services",
        "equipment-types",
        "repair-item-types",
        "product-categories",
        "contact-channels",
    ):
        entity = dict(catalog)[resource]
        call(
            "DELETE",
            f"{prefix}/catalog/{resource}/{{row_id}}",
            f"{entity}.deleted",
            entity,
            path=f"{prefix}/catalog/{resource}/{rows[resource]['id']}",
            status=204,
            entity_id=rows[resource]["id"],
        )
    call(
        "DELETE",
        f"{prefix}/roles/{{role_id}}",
        "role.deleted",
        "role",
        path=f"{prefix}/roles/{role['id']}",
        status=204,
        entity_id=role["id"],
    )

    actor = user["id"]
    login = call(
        "POST",
        f"{prefix}/auth/login",
        "auth.login",
        "user",
        entity_id=actor,
        body={"username": user["username"], "password": "replacement password"},
    )
    with TestClient(
        admin.client.app, headers={"Authorization": f"Bearer {login['access_token']}"}
    ) as staff:
        client = staff
        call(
            "PATCH",
            f"{prefix}/auth/me",
            "user.profile_updated",
            "user",
            body={"full_name": "Own edit"},
        )
        call(
            "POST",
            f"{prefix}/auth/change-password",
            "auth.password_changed",
            "user",
            body={"current_password": "replacement password", "new_password": "changed password"},
            status=204,
            entity_id=actor,
        )
        call("POST", f"{prefix}/auth/logout", "auth.logout", "user", status=204, entity_id=actor)
    assert seen == {
        (method, path)
        for method, path in api_routes(admin.client.app)
        if method in {"POST", "PUT", "PATCH", "DELETE"}
    }
    with sm() as session:
        details = json.dumps([e.details for e in session.scalars(select(AuditEvent))])
    for secret in (
        PASSWORD,
        "replacement password",
        "changed password",
        login["access_token"],
        admin.token,
    ):
        assert secret not in details
