import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep, utcnow
from app.core.errors import conflict
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import CatalogKind, require_active
from app.modules.purchasing.models import (
    PurchaseLine,
    PurchaseOrder,
    PurchaseRequest,
    PurchaseStatus,
)
from app.modules.purchasing.permissions import PURCHASING_MANAGE, PURCHASING_READ
from app.modules.purchasing.schemas import (
    OrderCreate,
    OrderRead,
    OrderUpdate,
    RequestCreate,
    RequestRead,
)
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(tags=["purchasing"])
Reader = Annotated[Auth, Depends(require(PURCHASING_READ))]
Manager = Annotated[Auth, Depends(require(PURCHASING_MANAGE))]
REQUEST_MISSING = error_response("Purchase request not found.")
ORDER_MISSING = error_response("Purchase order not found.")


@router.get(
    "/purchase-requests",
    summary="List supply requests",
    responses=permission_responses(PURCHASING_READ),
)
def list_requests(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
) -> Page[RequestRead]:
    """List current and historical supply requests, newest first."""
    return paginate(
        session,
        select(PurchaseRequest).order_by(PurchaseRequest.created_at.desc(), PurchaseRequest.id),
        page,
        RequestRead,
    )


@router.get(
    "/purchase-requests/{request_id}",
    summary="Get a supply request",
    responses={**permission_responses(PURCHASING_READ), 404: REQUEST_MISSING},
)
def get_request(request_id: uuid.UUID, auth: Reader, session: SessionDep) -> RequestRead:
    """Get the requested supplies, their quantities, and the linked purchase order ID."""
    return RequestRead.model_validate(
        get_or_404(session, PurchaseRequest, request_id, "purchase request")
    )


@router.post(
    "/purchase-requests",
    status_code=201,
    summary="Record a supply request",
    responses={
        **permission_responses(PURCHASING_MANAGE),
        409: error_response("A referenced supply changed concurrently."),
        422: unprocessable_response("a selected supply is unavailable"),
    },
)
def create_request(
    body: RequestCreate, auth: Manager, request: Request, session: SessionDep
) -> RequestRead:
    """Record requested catalog supplies and quantities. A request can feed one purchase order."""
    lines = []
    for line in sorted(body.lines, key=lambda row: row.supply_id):
        require_active(session, CatalogKind.SUPPLY, line.supply_id)
        lines.append(
            PurchaseLine(
                supply_id=line.supply_id,
                unit=line.unit,
                quantity=line.quantity.quantize(Decimal("0.001")),
            )
        )
    row = PurchaseRequest(requested_by_id=auth.user.id, notes=body.notes, lines=lines)
    session.add(row)
    flush_or_conflict(session, "supply changed concurrently")
    audit.record(
        session,
        "purchase_request.created",
        actor_id=auth.user.id,
        entity_type="purchase_request",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"line_count": len(row.lines)},
    )
    return RequestRead.model_validate(row)


@router.post(
    "/purchase-requests/{request_id}/cancel",
    summary="Cancel a supply request",
    responses={
        **permission_responses(PURCHASING_MANAGE),
        404: REQUEST_MISSING,
        409: error_response("The request already has a purchase order."),
    },
)
def cancel_request(
    request_id: uuid.UUID, auth: Manager, request: Request, session: SessionDep
) -> RequestRead:
    """Cancel a request that has no purchase order and retain its lines."""
    row = get_or_404(session, PurchaseRequest, request_id, "purchase request", for_update=True)
    if row.order is not None:
        raise conflict("request already has an order")
    if row.is_cancelled:
        return RequestRead.model_validate(row)
    row.is_cancelled = True
    session.flush()
    audit.record(
        session,
        "purchase_request.cancelled",
        actor_id=auth.user.id,
        entity_type="purchase_request",
        entity_id=row.id,
        ip_address=client_ip(request),
    )
    return RequestRead.model_validate(row)


@router.post(
    "/purchase-requests/{request_id}/order",
    status_code=201,
    summary="Record a purchase order",
    responses={
        **permission_responses(PURCHASING_MANAGE),
        404: REQUEST_MISSING,
        409: error_response("This request is cancelled or already has an order."),
        422: unprocessable_response("a requested supply is unavailable"),
    },
)
def create_order(
    request_id: uuid.UUID, body: OrderCreate, auth: Manager, request: Request, session: SessionDep
) -> OrderRead:
    """Record an order for all requested lines and capture the supplier and their reference."""
    source = get_or_404(session, PurchaseRequest, request_id, "purchase request", for_update=True)
    if source.is_cancelled or source.order is not None:
        raise conflict("request is cancelled or already has an order")
    for line in source.lines:
        require_active(session, CatalogKind.SUPPLY, line.supply_id)
    row = PurchaseOrder(request=source, **body.model_dump())
    source.updated_at = utcnow()
    session.add(row)
    flush_or_conflict(session, "request already has an order")
    audit.record(
        session,
        "purchase_order.created",
        actor_id=auth.user.id,
        entity_type="purchase_order",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"request_id": str(source.id)},
    )
    return OrderRead.model_validate(row)


@router.get(
    "/purchase-orders",
    summary="List purchase orders",
    responses=permission_responses(PURCHASING_READ),
)
def list_orders(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    status: PurchaseStatus | None = None,
) -> Page[OrderRead]:
    """List purchase orders newest first, optionally filtered by status."""
    stmt = select(PurchaseOrder).order_by(PurchaseOrder.created_at.desc(), PurchaseOrder.id)
    if status is not None:
        stmt = stmt.where(PurchaseOrder.status == status)
    return paginate(session, stmt, page, OrderRead)


@router.get(
    "/purchase-orders/{order_id}",
    summary="Get a purchase order",
    responses={**permission_responses(PURCHASING_READ), 404: ORDER_MISSING},
)
def get_order(order_id: uuid.UUID, auth: Reader, session: SessionDep) -> OrderRead:
    """Get a purchase order and the request containing its line quantities."""
    return OrderRead.model_validate(get_or_404(session, PurchaseOrder, order_id, "purchase order"))


@router.patch(
    "/purchase-orders/{order_id}",
    summary="Update purchase order status",
    responses={
        **permission_responses(PURCHASING_MANAGE),
        404: ORDER_MISSING,
        409: error_response("The order is already closed in a different status."),
    },
)
def update_order(
    order_id: uuid.UUID, body: OrderUpdate, auth: Manager, request: Request, session: SessionDep
) -> OrderRead:
    """Mark an ordered purchase as received or cancelled. Receiving records procurement progress."""
    row = get_or_404(session, PurchaseOrder, order_id, "purchase order", for_update=True)
    if not row.permits(body.status):
        raise conflict("purchase order is closed")
    if row.status == body.status:
        return OrderRead.model_validate(row)
    row.status = body.status
    session.flush()
    audit.record(
        session,
        "purchase_order.status_changed",
        actor_id=auth.user.id,
        entity_type="purchase_order",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"status": row.status},
    )
    return OrderRead.model_validate(row)
