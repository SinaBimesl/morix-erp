"""Public count projection for management reporting."""

from sqlalchemy import Select

from app.core.crud import grouped_status_counts
from app.modules.purchasing.models import PurchaseOrder


def order_counts() -> Select[tuple[str, str, int]]:
    return grouped_status_counts("purchasing", PurchaseOrder.status)
