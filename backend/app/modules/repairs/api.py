import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import changes, client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep, utcnow
from app.core.errors import conflict
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import CatalogKind, require_active, require_repair_services
from app.modules.customers.lookups import require_active_customer
from app.modules.repairs.models import RepairOrder, RepairStatus
from app.modules.repairs.permissions import REPAIRS_MANAGE, REPAIRS_READ
from app.modules.repairs.schemas import RepairCreate, RepairRead, RepairUpdate
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(prefix="/repair-orders", tags=["repairs"])
Reader = Annotated[Auth, Depends(require(REPAIRS_READ))]
Manager = Annotated[Auth, Depends(require(REPAIRS_MANAGE))]
MISSING = error_response("Repair order not found.")


@router.get("", summary="List repair orders", responses=permission_responses(REPAIRS_READ))
def list_orders(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    status: RepairStatus | None = None,
    customer_id: uuid.UUID | None = None,
) -> Page[RepairRead]:
    """List repair orders newest first, optionally filtered by status or customer ID."""
    stmt = select(RepairOrder).order_by(RepairOrder.created_at.desc(), RepairOrder.id)
    if status is not None:
        stmt = stmt.where(RepairOrder.status == status)
    if customer_id is not None:
        stmt = stmt.where(RepairOrder.customer_id == customer_id)
    return paginate(session, stmt, page, RepairRead)


@router.get(
    "/{order_id}",
    summary="Get a repair order",
    responses={**permission_responses(REPAIRS_READ), 404: MISSING},
)
def get_order(order_id: uuid.UUID, auth: Reader, session: SessionDep) -> RepairRead:
    """Get the repair intake record, selected services, and current status."""
    return RepairRead.model_validate(get_or_404(session, RepairOrder, order_id, "repair order"))


@router.post(
    "",
    status_code=201,
    summary="Receive a repair order",
    responses={
        **permission_responses(REPAIRS_MANAGE),
        409: error_response("A referenced record changed concurrently."),
        422: unprocessable_response(
            "a customer, item type, or selected service is unavailable "
            "or a service does not apply to the item type"
        ),
    },
)
def create_order(
    body: RepairCreate, auth: Manager, request: Request, session: SessionDep
) -> RepairRead:
    """Receive a customer's item. Services can be selected at intake or later."""
    require_active_customer(session, body.customer_id)
    require_active(session, CatalogKind.REPAIR_ITEM_TYPE, body.item_type_id)
    ids = set(body.service_ids)
    require_repair_services(session, body.item_type_id, ids)
    row = RepairOrder(**body.model_dump(exclude={"service_ids"}))
    row.set_services(ids)
    session.add(row)
    flush_or_conflict(session, "repair reference changed concurrently")
    audit.record(
        session,
        "repair_order.created",
        actor_id=auth.user.id,
        entity_type="repair_order",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={
            "customer_id": str(row.customer_id),
            "item_type_id": str(row.item_type_id),
            "service_ids": [str(service_id) for service_id in row.service_ids],
        },
    )
    return RepairRead.model_validate(row)


@router.patch(
    "/{order_id}",
    summary="Update a repair order",
    responses={
        **permission_responses(REPAIRS_MANAGE),
        404: MISSING,
        409: error_response(
            "The order is closed, the transition is invalid, or a reference changed."
        ),
        422: unprocessable_response(
            "a field is null, or a new selection has an unavailable item type or service"
        ),
    },
)
def update_order(
    order_id: uuid.UUID, body: RepairUpdate, auth: Manager, request: Request, session: SessionDep
) -> RepairRead:
    """Edit an open repair or advance from received to in progress and then completed.

    An open repair may be cancelled. Completion and cancellation close the order.
    Supplying service IDs replaces the selection. New services must be active
    and applicable to the active item type. Prior selections can be kept or removed.
    """
    row = get_or_404(session, RepairOrder, order_id, "repair order", for_update=True)
    data = changes(body, required=("item_description", "reported_issue", "service_ids", "status"))
    fields = sorted(data)
    if not row.is_open:
        if data.keys() <= {"status"} and data.get("status", row.status) == row.status:
            return RepairRead.model_validate(row)
        raise conflict("repair order is closed")
    next_status = data.get("status", row.status)
    if not row.permits(next_status):
        raise conflict("invalid repair status transition")
    service_details = {}
    if "service_ids" in data:
        ids = set(data.pop("service_ids"))
        previous_ids = set(row.service_ids)
        added = ids - previous_ids
        if added:
            require_active(session, CatalogKind.REPAIR_ITEM_TYPE, row.item_type_id)
            require_repair_services(session, row.item_type_id, added)
        if ids != previous_ids:
            row.set_services(ids)
            row.updated_at = utcnow()
        service_details["service_ids"] = [str(service_id) for service_id in sorted(ids)]
    before = row.status
    for field, value in data.items():
        setattr(row, field, value)
    flush_or_conflict(session, "repair reference changed concurrently")
    audit.record(
        session,
        "repair_order.updated",
        actor_id=auth.user.id,
        entity_type="repair_order",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={
            "fields": fields,
            "previous_status": before,
            "status": row.status,
            **service_details,
        },
    )
    return RepairRead.model_validate(row)
