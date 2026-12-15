"""Public count projection for management reporting."""

from sqlalchemy import Select

from app.core.crud import grouped_status_counts
from app.modules.production.models import ProductionOrder


def order_counts() -> Select[tuple[str, str, int]]:
    return grouped_status_counts("production", ProductionOrder.status)
