import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import client_ip, get_or_404
from app.core.db import SessionDep
from app.core.errors import conflict, unprocessable
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import active_product_classification
from app.modules.production.models import (
    MANUFACTURED_PRODUCT_CODES,
    REPAIR_ONLY_GUITAR_CODES,
    ProductionOrder,
    ProductionStatus,
)
from app.modules.production.permissions import PRODUCTION_MANAGE, PRODUCTION_READ
from app.modules.production.schemas import ProductionCreate, ProductionRead, ProgressUpdate
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(prefix="/production-orders", tags=["production"])
Reader = Annotated[Auth, Depends(require(PRODUCTION_READ))]
Manager = Annotated[Auth, Depends(require(PRODUCTION_MANAGE))]
MISSING = error_response("Production order not found.")


@router.get("", summary="List production orders", responses=permission_responses(PRODUCTION_READ))
def list_orders(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    status: ProductionStatus | None = None,
    product_id: uuid.UUID | None = None,
) -> Page[ProductionRead]:
    """List production orders newest first, optionally filtered by status or product."""
    stmt = select(ProductionOrder).order_by(ProductionOrder.created_at.desc(), ProductionOrder.id)
    if status is not None:
        stmt = stmt.where(ProductionOrder.status == status)
    if product_id is not None:
        stmt = stmt.where(ProductionOrder.product_id == product_id)
    return paginate(session, stmt, page, ProductionRead)


@router.get(
    "/{order_id}",
    summary="Get a production order",
    responses={**permission_responses(PRODUCTION_READ), 404: MISSING},
)
def get_order(order_id: uuid.UUID, auth: Reader, session: SessionDep) -> ProductionRead:
    """Get planned and completed quantities for an order."""
    return ProductionRead.model_validate(
        get_or_404(session, ProductionOrder, order_id, "production order")
    )


@router.post(
    "",
    status_code=201,
    summary="Plan a production order",
    responses={
        **permission_responses(PRODUCTION_MANAGE),
        422: unprocessable_response("the product is unavailable or outside manufacturing scope"),
    },
)
def create_order(
    body: ProductionCreate, auth: Manager, request: Request, session: SessionDep
) -> ProductionRead:
    """Plan a quantity of one catalog product in the confirmed manufacturing scope."""
    code, is_part = active_product_classification(session, body.product_id)
    if code in REPAIR_ONLY_GUITAR_CODES or (code not in MANUFACTURED_PRODUCT_CODES and not is_part):
        raise unprocessable("product is outside the confirmed manufacturing scope")
    row = ProductionOrder(**body.model_dump())
    session.add(row)
    session.flush()
    audit.record(
        session,
        "production_order.created",
        actor_id=auth.user.id,
        entity_type="production_order",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"product_id": str(row.product_id), "quantity": row.quantity},
    )
    return ProductionRead.model_validate(row)


@router.patch(
    "/{order_id}",
    summary="Record production progress",
    responses={
        **permission_responses(PRODUCTION_MANAGE),
        404: MISSING,
        409: error_response(
            "The progress would regress, exceed the plan, or violate the lifecycle."
        ),
    },
)
def update_order(
    order_id: uuid.UUID, body: ProgressUpdate, auth: Manager, request: Request, session: SessionDep
) -> ProductionRead:
    """Advance planned work to in progress before completing it. Completion requires the full
    quantity. Cancellation closes the order and retains the completed quantity.
    """
    row = get_or_404(session, ProductionOrder, order_id, "production order", for_update=True)
    if not row.permits(body.status, body.completed_quantity):
        raise conflict("invalid production status or completed quantity")
    if (row.status, row.completed_quantity) == (body.status, body.completed_quantity):
        return ProductionRead.model_validate(row)
    row.status = body.status
    row.completed_quantity = body.completed_quantity
    session.flush()
    audit.record(
        session,
        "production_order.progress_recorded",
        actor_id=auth.user.id,
        entity_type="production_order",
        entity_id=row.id,
        ip_address=client_ip(request),
        details={"status": row.status, "completed_quantity": row.completed_quantity},
    )
    return ProductionRead.model_validate(row)
