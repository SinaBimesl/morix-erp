import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core import audit
from app.core.crud import client_ip, flush_or_conflict, get_or_404
from app.core.db import SessionDep
from app.core.errors import conflict
from app.core.openapi import error_response, unprocessable_response
from app.core.pagination import Page, PageParams, page_params, paginate
from app.modules.catalog.lookups import CatalogKind, require_active
from app.modules.inventory.models import StockItem, StockMovement
from app.modules.inventory.permissions import INVENTORY_MANAGE, INVENTORY_READ
from app.modules.inventory.schemas import (
    MovementCreate,
    MovementRead,
    StockItemCreate,
    StockItemRead,
    StockItemState,
)
from app.modules.inventory.service import post_movement
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(prefix="/inventory/items", tags=["inventory"])
Reader = Annotated[Auth, Depends(require(INVENTORY_READ))]
Manager = Annotated[Auth, Depends(require(INVENTORY_MANAGE))]
MISSING = error_response("Stock item not found.")


@router.get("", summary="List stock balances", responses=permission_responses(INVENTORY_READ))
def list_items(
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
    include_inactive: bool = False,
) -> Page[StockItemRead]:
    """List stock items and current balances in registration order."""
    stmt = select(StockItem).order_by(StockItem.created_at, StockItem.id)
    if not include_inactive:
        stmt = stmt.where(StockItem.is_active)
    return paginate(session, stmt, page, StockItemRead)


@router.get(
    "/{item_id}",
    summary="Get a stock item",
    responses={**permission_responses(INVENTORY_READ), 404: MISSING},
)
def get_item(item_id: uuid.UUID, auth: Reader, session: SessionDep) -> StockItemRead:
    """Get the fixed unit, catalog reference and current balance."""
    return StockItemRead.model_validate(get_or_404(session, StockItem, item_id, "stock item"))


@router.post(
    "",
    status_code=201,
    summary="Register a stock item",
    responses={
        **permission_responses(INVENTORY_MANAGE),
        409: error_response("The reference already has a stock item."),
        422: unprocessable_response("the catalog reference is unavailable"),
    },
)
def create_item(
    body: StockItemCreate, auth: Manager, request: Request, session: SessionDep
) -> StockItemRead:
    """Create stock for one product or supply. The initial balance is zero."""
    if body.supply_id is not None:
        require_active(session, CatalogKind.SUPPLY, body.supply_id)
    elif body.product_id is not None:
        require_active(session, CatalogKind.PRODUCT, body.product_id)
    item = StockItem(**body.model_dump())
    session.add(item)
    flush_or_conflict(session, "catalog reference already has a stock item")
    audit.record(
        session,
        "stock_item.created",
        actor_id=auth.user.id,
        entity_type="stock_item",
        entity_id=item.id,
        ip_address=client_ip(request),
    )
    return StockItemRead.model_validate(item)


@router.get(
    "/{item_id}/movements",
    summary="List stock movements",
    responses={**permission_responses(INVENTORY_READ), 404: MISSING},
)
def list_movements(
    item_id: uuid.UUID,
    auth: Reader,
    session: SessionDep,
    page: Annotated[PageParams, Depends(page_params)],
) -> Page[MovementRead]:
    """List recorded quantity changes and post-movement balances, newest first."""
    get_or_404(session, StockItem, item_id, "stock item")
    stmt = (
        select(StockMovement)
        .where(StockMovement.item_id == item_id)
        .order_by(StockMovement.recorded_at.desc(), StockMovement.id)
    )
    return paginate(session, stmt, page, MovementRead)


@router.post(
    "/{item_id}/movements",
    status_code=201,
    summary="Post a stock movement",
    responses={
        **permission_responses(INVENTORY_MANAGE),
        404: MISSING,
        409: error_response("The resulting balance is out of range or the replay key was reused."),
    },
)
def create_movement(
    item_id: uuid.UUID, body: MovementCreate, auth: Manager, request: Request, session: SessionDep
) -> MovementRead:
    """Add a signed quantity in the item's fixed unit. Replay a request ID with the same delta
    and reason to retrieve its original movement without posting it again.
    """
    movement = post_movement(
        session, item_id, **body.model_dump(), actor_id=auth.user.id, ip_address=client_ip(request)
    )
    return MovementRead.model_validate(movement)


@router.patch(
    "/{item_id}",
    summary="Activate or deactivate a stock item",
    responses={
        **permission_responses(INVENTORY_MANAGE),
        404: MISSING,
        409: error_response("Only zero-balance items can be deactivated."),
    },
)
def set_item_state(
    item_id: uuid.UUID, body: StockItemState, auth: Manager, request: Request, session: SessionDep
) -> StockItemRead:
    """Retain the fixed reference and all movements. Deactivation requires zero stock.

    Reactivation reuses the same balance ledger; a second item is never created.
    """
    row = get_or_404(session, StockItem, item_id, "stock item", for_update=True)
    if not body.is_active and row.balance != 0:
        raise conflict("stock item must have zero balance before deactivation")
    if row.is_active != body.is_active:
        row.is_active = body.is_active
        audit.record(
            session,
            "stock_item.state_changed",
            actor_id=auth.user.id,
            entity_type="stock_item",
            entity_id=row.id,
            ip_address=client_ip(request),
            details={"is_active": row.is_active},
        )
        session.flush()
    return StockItemRead.model_validate(row)
