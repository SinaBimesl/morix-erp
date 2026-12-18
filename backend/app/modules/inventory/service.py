import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import audit
from app.core.crud import get_or_404
from app.core.errors import conflict
from app.modules.inventory.models import MAX_BALANCE, StockItem, StockMovement


def post_movement(
    session: Session,
    item_id: uuid.UUID,
    *,
    request_id: uuid.UUID,
    delta: Decimal,
    reason: str,
    actor_id: uuid.UUID,
    ip_address: str | None,
) -> StockMovement:
    item = get_or_404(session, StockItem, item_id, "stock item", for_update=True)
    existing = session.scalar(
        select(StockMovement).where(
            StockMovement.item_id == item_id, StockMovement.request_id == request_id
        )
    )
    if existing is not None:
        if (existing.delta, existing.reason) != (delta, reason):
            raise conflict("request ID is already in use for a different movement")
        return existing

    if not item.is_active:
        raise conflict("stock item is inactive")

    delta = delta.quantize(Decimal("0.001"))
    balance_after = item.balance + delta
    if not 0 <= balance_after <= MAX_BALANCE:
        raise conflict("movement would put the balance outside its allowed range")

    item.balance = balance_after
    movement = StockMovement(
        item_id=item_id,
        request_id=request_id,
        delta=delta,
        balance_after=balance_after,
        reason=reason,
        recorded_by_id=actor_id,
    )
    session.add(movement)
    session.flush()
    audit.record(
        session,
        "stock_movement.posted",
        actor_id=actor_id,
        entity_type="stock_movement",
        entity_id=movement.id,
        ip_address=ip_address,
        details={"item_id": str(item_id), "delta": str(delta), "balance_after": str(balance_after)},
    )
    return movement
