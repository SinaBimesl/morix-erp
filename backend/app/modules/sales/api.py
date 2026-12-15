import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import client_ip, get_or_404
from app.core.db import SessionDep
from app.core.errors import conflict
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import CatalogKind, require_active
from app.modules.customers.lookups import require_active_customer
from app.modules.sales.models import SaleLine, SaleOrder, SaleStatus
from app.modules.sales.permissions import SALES_MANAGE, SALES_READ
from app.modules.sales.schemas import SaleCreate, SaleRead, SaleUpdate
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(prefix="/sales-orders", tags=["sales"])
Reader = Annotated[Auth, Depends(require(SALES_READ))]
Manager = Annotated[Auth, Depends(require(SALES_MANAGE))]
MISSING = error_response("Sales order not found.")


@router.get("", summary="List sales orders", responses=permission_responses(SALES_READ))
def list_orders(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    status: SaleStatus | None = None,
    customer_id: uuid.UUID | None = None,
) -> Page[SaleRead]:
    """List orders newest first, optionally filtered by status or customer."""
    stmt = select(SaleOrder).order_by(SaleOrder.created_at.desc(), SaleOrder.id)
    if status is not None:
        stmt = stmt.where(SaleOrder.status == status)
    if customer_id is not None:
        stmt = stmt.where(SaleOrder.customer_id == customer_id)
    return paginate(session, stmt, page, SaleRead)


@router.get(
    "/{order_id}",
    summary="Get a sales order",
    responses={**permission_responses(SALES_READ), 404: MISSING},
)
def get_order(order_id: uuid.UUID, auth: Reader, session: SessionDep) -> SaleRead:
    """Get the customer ID, product quantities, and fulfillment status."""
    return SaleRead.model_validate(get_or_404(session, SaleOrder, order_id, "sales order"))


@router.post(
    "",
    status_code=201,
    summary="Record a sales order",
    responses={
        **permission_responses(SALES_MANAGE),
        422: unprocessable_response("the selected customer or a catalog product is unavailable"),
    },
)
def create_order(
    body: SaleCreate, auth: Manager, request: Request, session: SessionDep
) -> SaleRead:
    """Record an open customer order with at least one product and quantity."""
    require_active_customer(session, body.customer_id)
    lines = []
    for line in sorted(body.lines, key=lambda row: row.product_id):
        require_active(session, CatalogKind.PRODUCT, line.product_id)
        lines.append(SaleLine(**line.model_dump()))
    order = SaleOrder(customer_id=body.customer_id, notes=body.notes, lines=lines)
    session.add(order)
    session.flush()
    audit.record(
        session,
        "sales_order.created",
        actor_id=auth.user.id,
        entity_type="sales_order",
        entity_id=order.id,
        ip_address=client_ip(request),
        details={"customer_id": str(order.customer_id), "line_count": len(lines)},
    )
    return SaleRead.model_validate(order)


@router.patch(
    "/{order_id}",
    summary="Update sales order status",
    responses={
        **permission_responses(SALES_MANAGE),
        404: MISSING,
        409: error_response("The order is already closed in a different status."),
    },
)
def update_order(
    order_id: uuid.UUID, body: SaleUpdate, auth: Manager, request: Request, session: SessionDep
) -> SaleRead:
    """Mark an open order fulfilled or cancelled. Both statuses close the order."""
    order = get_or_404(session, SaleOrder, order_id, "sales order", for_update=True)
    if not order.permits(body.status):
        raise conflict("sales order is closed")
    if order.status == body.status:
        return SaleRead.model_validate(order)
    order.status = body.status
    session.flush()
    audit.record(
        session,
        "sales_order.status_changed",
        actor_id=auth.user.id,
        entity_type="sales_order",
        entity_id=order.id,
        ip_address=client_ip(request),
        details={"status": order.status},
    )
    return SaleRead.model_validate(order)
