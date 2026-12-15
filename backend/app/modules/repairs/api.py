import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import changes, client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep, utcnow
from app.core.errors import conflict, unprocessable
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import CatalogKind, require_active, require_repair_services
from app.modules.customers.lookups import require_active_customer
from app.modules.repairs.models import RepairOrder, RepairStageEvent, RepairStatus
from app.modules.repairs.permissions import REPAIRS_MANAGE, REPAIRS_READ
from app.modules.repairs.schemas import RepairCreate, RepairRead, RepairStageRead, RepairUpdate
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


@router.get(
    "/{order_id}/history",
    summary="List repair stage history",
    responses={**permission_responses(REPAIRS_READ), 404: MISSING},
)
def list_history(
    order_id: uuid.UUID,
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
) -> Page[RepairStageRead]:
    """List recorded stage changes in chronological order. Legacy stages may predate history."""
    get_or_404(session, RepairOrder, order_id, "repair order")
    stmt = (
        select(RepairStageEvent)
        .where(RepairStageEvent.order_id == order_id)
        .order_by(RepairStageEvent.recorded_at, RepairStageEvent.id)
    )
    return paginate(session, stmt, page, RepairStageRead)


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
    session.add(
        RepairStageEvent(order_id=row.id, actor_id=auth.user.id, status=RepairStatus.RECEIVED)
    )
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
            "a required field is null, a stage note is missing or misplaced, "
            "or a new selection has an unavailable item type or service"
        ),
    },
)
def update_order(
    order_id: uuid.UUID, body: RepairUpdate, auth: Manager, request: Request, session: SessionDep
) -> RepairRead:
    """Edit an open repair or record its next workflow stage.

    Intake advances through diagnosis, approval, repair, quality control, readiness
    for handover, and handover. Quality control can send the repair back for rework.
    Handover and cancellation close the order. Historical completed orders stay closed.
    Supplying service IDs replaces the selection. New services must be active
    and applicable to the active item type. Prior selections can be kept or removed.
    """
    row = get_or_404(session, RepairOrder, order_id, "repair order", for_update=True)
    data = changes(body, required=("item_description", "reported_issue", "service_ids", "status"))
    fields = sorted(data)
    note = data.pop("transition_note", None)
    before = row.status
    next_status = data.get("status", before)
    if note is not None and next_status == before:
        raise unprocessable("transition_note requires a status change")
    if not row.is_open:
        if data.keys() <= {"status"} and data.get("status", row.status) == row.status:
            return RepairRead.model_validate(row)
        raise conflict("repair order is closed")
    if not row.permits(next_status):
        raise conflict("invalid repair status transition")
    if (
        next_status != before
        and note is None
        and (
            next_status == RepairStatus.DIAGNOSED
            or (before == RepairStatus.QUALITY_CONTROL and next_status == RepairStatus.IN_PROGRESS)
        )
    ):
        raise unprocessable("transition_note is required for diagnosis and rework")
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
    for field, value in data.items():
        setattr(row, field, value)
    if next_status != before:
        session.add(
            RepairStageEvent(
                order_id=row.id,
                actor_id=auth.user.id,
                previous_status=before,
                status=next_status,
                note=note,
            )
        )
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
