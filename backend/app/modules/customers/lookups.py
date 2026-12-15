"""Public customer lookup for opening a business record."""

import uuid

from sqlalchemy.orm import Session

from app.core.errors import unprocessable
from app.modules.customers.models import Customer


def require_active_customer(session: Session, customer_id: uuid.UUID) -> None:
    customer = session.get(Customer, customer_id, with_for_update={"read": True})
    if customer is None or not customer.is_active:
        raise unprocessable("customer must exist and be active")
