"""Public read/lock interface for internal business-record links."""

import uuid

from sqlalchemy.orm import Session

from app.core.crud import get_or_404
from app.modules.production.models import ProductionOrder


def require_record(session: Session, record_id: uuid.UUID) -> None:
    get_or_404(session, ProductionOrder, record_id, "production record")
