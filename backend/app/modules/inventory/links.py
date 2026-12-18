import uuid

from sqlalchemy.orm import Session

from app.core.crud import get_or_404
from app.modules.inventory.models import StockItem


def require_record(session: Session, item_id: uuid.UUID, *, unit: str | None = None) -> None:
    from app.core.errors import unprocessable

    row = get_or_404(session, StockItem, item_id, "stock item")
    if unit is not None and row.unit != unit:
        raise unprocessable("material unit must match the stock item unit")
