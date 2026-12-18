import uuid

from sqlalchemy.orm import Session

from app.core.crud import get_or_404
from app.modules.production.models import ProductionOrder


def lock_order(session: Session, order_id: uuid.UUID) -> bool:
    row = get_or_404(session, ProductionOrder, order_id, "production order", for_update=True)
    return row.status in {"planned", "in_progress"}
