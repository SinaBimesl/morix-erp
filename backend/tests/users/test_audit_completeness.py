"""Every registered HTTP mutation has a persisted, correctly attributed event."""

import json
import uuid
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
        ("warranty-categories", "warranty_category"),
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
        "warranty-categories",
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

    customer = call(
        "POST",
        f"{prefix}/customers",
        "customer.created",
        "customer",
        status=201,
        body={
            "display_name": "Private customer name",
            "phone": "+989123456789",
            "email": "private-customer@example.com",
        },
    )
    item_type = client.post(
        f"{prefix}/catalog/repair-item-types", json={"code": "repair-item", "name": "Repair item"}
    ).json()
    repair = call(
        "POST",
        f"{prefix}/repair-orders",
        "repair_order.created",
        "repair_order",
        status=201,
        body={
            "customer_id": customer["id"],
            "item_type_id": item_type["id"],
            "item_description": "Guitar",
            "reported_issue": "Private repair notes",
        },
    )
    call(
        "PATCH",
        f"{prefix}/repair-orders/{{order_id}}",
        "repair_order.updated",
        "repair_order",
        path=f"{prefix}/repair-orders/{repair['id']}",
        body={"status": "diagnosed", "transition_note": "Fret wear"},
    )
    product = client.post(
        f"{prefix}/catalog/product-categories", json={"code": "part", "name": "Part"}
    ).json()
    sale = call(
        "POST",
        f"{prefix}/sales-orders",
        "sales_order.created",
        "sales_order",
        body={
            "customer_id": customer["id"],
            "notes": "Private sales notes",
            "lines": [{"product_id": product["id"], "quantity": 2}],
        },
        status=201,
    )
    call(
        "PATCH",
        f"{prefix}/sales-orders/{{order_id}}",
        "sales_order.status_changed",
        "sales_order",
        path=f"{prefix}/sales-orders/{sale['id']}",
        body={"status": "fulfilled"},
    )
    category = client.post(
        f"{prefix}/catalog/warranty-categories", json={"code": "guitar", "name": "Guitar"}
    ).json()
    inquiry = call(
        "POST",
        f"{prefix}/warranty-inquiries",
        "warranty_inquiry.created",
        "warranty_inquiry",
        body={
            "customer_id": customer["id"],
            "category_id": category["id"],
            "summary": "Private warranty question",
        },
        status=201,
    )
    call(
        "PATCH",
        f"{prefix}/warranty-inquiries/{{inquiry_id}}",
        "warranty_inquiry.updated",
        "warranty_inquiry",
        path=f"{prefix}/warranty-inquiries/{inquiry['id']}",
        body={"is_archived": True},
    )
    coverage = call(
        "POST",
        f"{prefix}/warranty-coverages",
        "warranty_coverage.configured",
        "warranty_coverage",
        body={
            "customer_id": customer["id"],
            "category_id": category["id"],
            "item_reference": "Private instrument",
            "coverage": "Private warranty terms",
            "valid_from": "2026-01-01T00:00:00Z",
            "valid_until": "2027-01-01T00:00:00Z",
        },
        status=201,
    )
    call(
        "PATCH",
        f"{prefix}/warranty-coverages/{{coverage_id}}",
        "warranty_coverage.archived",
        "warranty_coverage",
        path=f"{prefix}/warranty-coverages/{coverage['id']}",
        body={"is_archived": True},
    )
    claim = call(
        "POST",
        f"{prefix}/warranty-claims",
        "warranty_claim.submitted",
        "warranty_claim",
        body={
            "customer_id": customer["id"],
            "category_id": category["id"],
            "inquiry_id": inquiry["id"],
            "summary": "Private claim",
        },
        status=201,
    )
    call(
        "PATCH",
        f"{prefix}/warranty-claims/{{claim_id}}",
        "warranty_claim.advanced",
        "warranty_claim",
        path=f"{prefix}/warranty-claims/{claim['id']}",
        body={"status": "in_review"},
    )

    equipment_type = client.post(
        f"{prefix}/catalog/equipment-types", json={"code": "compressor", "name": "Compressor"}
    ).json()
    task = client.post(
        f"{prefix}/catalog/maintenance-tasks",
        json={"code": "oil-check", "name": "Oil check", "equipment_type_id": equipment_type["id"]},
    ).json()
    equipment = call(
        "POST",
        f"{prefix}/equipment",
        "equipment.created",
        "equipment",
        status=201,
        body={
            "code": "compressor-a",
            "name": "Compressor A",
            "equipment_type_id": equipment_type["id"],
        },
    )
    call(
        "PATCH",
        f"{prefix}/equipment/{{equipment_id}}",
        "equipment.updated",
        "equipment",
        path=f"{prefix}/equipment/{equipment['id']}",
        body={"name": "Compressor B"},
    )
    call(
        "POST",
        f"{prefix}/equipment/{{equipment_id}}/maintenance",
        "maintenance_entry.created",
        "maintenance_entry",
        path=f"{prefix}/equipment/{equipment['id']}/maintenance",
        status=201,
        body={"task_id": task["id"], "notes": "Private maintenance notes"},
    )
    schedule_url = f"{prefix}/equipment/{equipment['id']}/maintenance-schedules"
    schedule_template = f"{prefix}/equipment/{{equipment_id}}/maintenance-schedules"
    schedule = call(
        "POST",
        schedule_template,
        "maintenance_schedule.created",
        "maintenance_schedule",
        path=schedule_url,
        status=201,
        body={"task_id": task["id"], "next_due_at": "2026-01-01T00:00:00Z", "interval_days": 30},
    )
    call(
        "PATCH",
        f"{schedule_template}/{{schedule_id}}",
        "maintenance_schedule.updated",
        "maintenance_schedule",
        path=f"{schedule_url}/{schedule['id']}",
        body={"is_active": False},
    )
    call(
        "PATCH",
        f"{prefix}/customers/{{customer_id}}",
        "customer.updated",
        "customer",
        path=f"{prefix}/customers/{customer['id']}",
        body={"is_active": False},
    )

    finance_url = f"{prefix}/finance/records"
    finance = call(
        "POST",
        finance_url,
        "financial_record.created",
        "financial_record",
        body={"kind": "income", "currency": "IRR", "description": "Manual entry", "amount": "42"},
        status=201,
    )
    finance_path = f"{finance_url}/{finance['id']}"
    record_template = f"{finance_url}/{{record_id}}"
    call(
        "PATCH",
        record_template,
        "financial_record.updated",
        "financial_record",
        path=finance_path,
        body={"reference": "Private invoice reference"},
    )
    call(
        "PATCH",
        f"{record_template}/status",
        "financial_record.status_changed",
        "financial_record",
        path=f"{finance_path}/status",
        body={"status": "open"},
    )
    payment = call(
        "POST",
        f"{record_template}/payments",
        "payment.recorded",
        "payment",
        path=f"{finance_path}/payments",
        body={"request_id": str(uuid.uuid4()), "currency": "IRR", "amount": "42"},
        status=201,
    )
    call(
        "POST",
        f"{record_template}/payments/{{payment_id}}/reversals",
        "payment.reversed",
        "payment",
        path=f"{finance_path}/payments/{payment['id']}/reversals",
        body={"request_id": str(uuid.uuid4()), "reason": "Private reason"},
        status=201,
    )

    supply = client.post(
        f"{prefix}/catalog/supplies", json={"code": "clear-coat", "name": "Clear coat"}
    ).json()
    stock = call(
        "POST",
        f"{prefix}/inventory/items",
        "stock_item.created",
        "stock_item",
        status=201,
        body={"supply_id": supply["id"], "unit": "litre"},
    )
    call(
        "POST",
        f"{prefix}/inventory/items/{{item_id}}/movements",
        "stock_movement.posted",
        "stock_movement",
        path=f"{prefix}/inventory/items/{stock['id']}/movements",
        body={"request_id": str(uuid.uuid4()), "delta": "2.5", "reason": "Private stock notes"},
        status=201,
    )

    requested = call(
        "POST",
        f"{prefix}/purchase-requests",
        "purchase_request.created",
        "purchase_request",
        body={
            "notes": "Private purchasing notes",
            "lines": [{"supply_id": supply["id"], "quantity": "3", "unit": "litre"}],
        },
        status=201,
    )
    purchase = call(
        "POST",
        f"{prefix}/purchase-requests/{{request_id}}/order",
        "purchase_order.created",
        "purchase_order",
        path=f"{prefix}/purchase-requests/{requested['id']}/order",
        body={"supplier_name": "Supplier"},
        status=201,
    )
    call(
        "PATCH",
        f"{prefix}/purchase-orders/{{order_id}}",
        "purchase_order.status_changed",
        "purchase_order",
        path=f"{prefix}/purchase-orders/{purchase['id']}",
        body={"status": "received"},
    )
    pending = client.post(
        f"{prefix}/purchase-requests",
        json={"lines": [{"supply_id": supply["id"], "quantity": "1", "unit": "litre"}]},
    ).json()
    call(
        "POST",
        f"{prefix}/purchase-requests/{{request_id}}/cancel",
        "purchase_request.cancelled",
        "purchase_request",
        path=f"{prefix}/purchase-requests/{pending['id']}/cancel",
    )

    amplifier = client.post(
        f"{prefix}/catalog/product-categories", json={"code": "amplifier", "name": "Amplifier"}
    ).json()
    production = call(
        "POST",
        f"{prefix}/production-orders",
        "production_order.created",
        "production_order",
        body={"product_id": amplifier["id"], "quantity": 3, "notes": "Private production notes"},
        status=201,
    )
    call(
        "PATCH",
        f"{prefix}/production-orders/{{order_id}}",
        "production_order.progress_recorded",
        "production_order",
        path=f"{prefix}/production-orders/{production['id']}",
        body={"status": "in_progress", "completed_quantity": 1},
    )

    # V1.1 mutations are exercised through the same independent persisted-event guard.
    client.post(
        f"{prefix}/inventory/items/{stock['id']}/movements",
        json={"request_id": str(uuid.uuid4()), "delta": "-2.5", "reason": "Correction"},
    )
    call(
        "PATCH",
        f"{prefix}/inventory/items/{{item_id}}",
        "stock_item.state_changed",
        "stock_item",
        path=f"{prefix}/inventory/items/{stock['id']}",
        body={"is_active": False},
    )
    client.patch(
        f"{prefix}/warranty-claims/{claim['id']}",
        json={"status": "approved", "decision_reason": "Manual decision"},
    )
    call(
        "PATCH",
        f"{prefix}/warranty-claims/{{claim_id}}/archive",
        "warranty_claim.archive_changed",
        "warranty_claim",
        path=f"{prefix}/warranty-claims/{claim['id']}/archive",
        body={"is_archived": True},
    )
    internal_task = call(
        "POST",
        f"{prefix}/tasks",
        "task.created",
        "task",
        status=201,
        body={"title": "Private internal task"},
    )
    task_path = f"{prefix}/tasks/{internal_task['id']}"
    call(
        "PATCH",
        f"{prefix}/tasks/{{task_id}}",
        "task.updated",
        "task",
        path=task_path,
        body={"status": "in_progress"},
    )
    call(
        "POST",
        f"{prefix}/tasks/{{task_id}}/notes",
        "task.note_added",
        "task",
        status=201,
        path=task_path + "/notes",
        body={"note": "Private task note"},
        entity_id=internal_task["id"],
    )
    for resource, order in (("repair-orders", repair), ("production-orders", production)):
        base = f"{prefix}/{resource}/{{order_id}}"
        actual = f"{prefix}/{resource}/{order['id']}"
        call(
            "PUT",
            base + "/assignees",
            "workshop.staff_assigned",
            "workshop_order",
            path=actual + "/assignees",
            body={"assignee_ids": [str(admin.user.id)]},
            entity_id=order["id"],
        )
        call(
            "POST",
            base + "/worklog",
            "workshop.entry_added",
            "workshop_entry",
            status=201,
            path=actual + "/worklog",
            body={
                "request_id": str(uuid.uuid4()),
                "kind": "note",
                "note": "Private workshop note",
                "performed_at": "2026-12-18T10:00:00Z",
            },
        )
        call(
            "POST",
            base + "/costs",
            "workshop.cost_added",
            "workshop_entry",
            status=201,
            path=actual + "/costs",
            body={
                "request_id": str(uuid.uuid4()),
                "description": "Private internal cost",
                "amount": "1.0001",
                "currency": "IRT",
            },
        )
    layout = [
        {"id": str(uuid.uuid4()), "kind": kind, "label": kind, "text": ""}
        for kind in ("customer", "lines", "totals")
    ]
    template = call(
        "POST",
        f"{prefix}/invoice-templates",
        "invoice_template.created",
        "invoice_template",
        status=201,
        body={"name": "Private template", "layout": layout},
    )
    call(
        "PATCH",
        f"{prefix}/invoice-templates/{{template_id}}",
        "invoice_template.versioned",
        "invoice_template",
        path=f"{prefix}/invoice-templates/{template['id']}",
        body={
            "expected_version": 1,
            "name": "Private template",
            "layout": layout,
            "is_archived": True,
        },
    )
    # The original customer was deliberately deactivated earlier.
    invoice_customer = client.post(
        f"{prefix}/customers", json={"display_name": "Invoice contact"}
    ).json()
    invoice = client.post(
        finance_url,
        json={
            "kind": "invoice",
            "currency": "IRR",
            "customer_id": invoice_customer["id"],
            "description": "Invoice",
            "lines": [{"description": "Line", "amount": "1.0001"}],
        },
    ).json()
    call(
        "PUT",
        f"{record_template}/presentation",
        "invoice_presentation.saved",
        "invoice_presentation",
        path=f"{finance_url}/{invoice['id']}/presentation",
        body={"expected_revision": 0, "layout": layout},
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
        "Private internal task",
        "Private task note",
        "Private workshop note",
        "Private internal cost",
        "Private template",
        "Private customer name",
        "Private repair notes",
        "Private maintenance notes",
        "Private stock notes",
        "Private purchasing notes",
        "Private production notes",
        "Private sales notes",
        "Private warranty question",
        "Private claim",
        "Private instrument",
        "Private warranty terms",
        "Private invoice reference",
        "Private reason",
        "+989123456789",
        "private-customer@example.com",
        admin.token,
    ):
        assert secret not in details
