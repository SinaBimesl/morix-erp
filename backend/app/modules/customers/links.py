"""Public read/lock interface for internal business-record links."""

import uuid

from sqlalchemy.orm import Session

from app.core.crud import get_or_404
from app.modules.customers.models import Customer


def require_record(session: Session, record_id: uuid.UUID) -> None:
    get_or_404(session, Customer, record_id, "customers record")
