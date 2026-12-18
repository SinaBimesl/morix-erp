import uuid

from sqlalchemy.orm import Session

from app.core.crud import get_or_404
from app.modules.repairs.models import RepairOrder


def lock_order(session: Session, order_id: uuid.UUID) -> bool:
    row = get_or_404(session, RepairOrder, order_id, "repair order", for_update=True)
    return row.is_open
