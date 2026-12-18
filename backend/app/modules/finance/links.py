"""Public read/lock interface for internal business-record links."""

import uuid

from sqlalchemy.orm import Session

from app.core.crud import get_or_404
from app.modules.finance.models import FinancialRecord


def require_record(session: Session, record_id: uuid.UUID) -> None:
    get_or_404(session, FinancialRecord, record_id, "finance record")


def lock_invoice(session: Session, record_id: uuid.UUID) -> None:
    from app.core.errors import conflict

    row = get_or_404(session, FinancialRecord, record_id, "financial record", for_update=True)
    if row.kind != "invoice":
        raise conflict("presentation requires an invoice")
