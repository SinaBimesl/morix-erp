import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep, utcnow
from app.core.errors import conflict, unprocessable
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import CatalogKind, active_product_classification, require_active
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


def _require_purchasable(
    session: SessionDep, supply_id: uuid.UUID | None, product_id: uuid.UUID | None
) -> None:
    if supply_id is not None:
        require_active(session, CatalogKind.SUPPLY, supply_id)
    elif product_id is not None:
        _, is_part = active_product_classification(session, product_id)
        if not is_part:
            raise unprocessable("only parts and accessories can be purchased as products")


@router.get(
    "/purchase-requests",
    summary="List purchase requests",
    responses=permission_responses(PURCHASING_READ),
)
def list_requests(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
) -> Page[RequestRead]:
    """List current and historical purchase requests for supplies or parts, newest first."""
    return paginate(
        session,
        select(PurchaseRequest).order_by(PurchaseRequest.created_at.desc(), PurchaseRequest.id),
        page,
        RequestRead,
    )


@router.get(
    "/purchase-requests/{request_id}",
    summary="Get a purchase request",
    responses={**permission_responses(PURCHASING_READ), 404: REQUEST_MISSING},
)
def get_request(request_id: uuid.UUID, auth: Reader, session: SessionDep) -> RequestRead:
    """Get the requested supplies or parts, their quantities, and the linked purchase order ID."""
    return RequestRead.model_validate(
        get_or_404(session, PurchaseRequest, request_id, "purchase request")
    )


@router.post(
    "/purchase-requests",
    status_code=201,
    summary="Record a purchase request",
    responses={
        **permission_responses(PURCHASING_MANAGE),
        409: error_response("A referenced record changed concurrently."),
        422: unprocessable_response(
            "a selected reference is unavailable or the product is outside parts and accessories"
        ),
    },
)
def create_request(
    body: RequestCreate, auth: Manager, request: Request, session: SessionDep
) -> RequestRead:
    """Request supplies or catalog parts in specified quantities for one purchase order."""
    lines = []
    for line in sorted(
        body.lines, key=lambda row: (row.supply_id is None, row.supply_id or row.product_id)
    ):
        _require_purchasable(session, line.supply_id, line.product_id)
        lines.append(
            PurchaseLine(
                supply_id=line.supply_id,
                product_id=line.product_id,
                unit=line.unit,
                quantity=line.quantity.quantize(Decimal("0.001")),
            )
        )
    row = PurchaseRequest(requested_by_id=auth.user.id, notes=body.notes, lines=lines)
    session.add(row)
    flush_or_conflict(session, "purchase reference changed concurrently")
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
    summary="Cancel a purchase request",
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
        422: unprocessable_response(
            "a requested reference is unavailable or outside purchasing scope"
        ),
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
        _require_purchasable(session, line.supply_id, line.product_id)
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
