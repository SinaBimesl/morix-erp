"""Public count projection for management reporting."""

from sqlalchemy import Select

from app.core.crud import grouped_status_counts
from app.modules.sales.models import SaleOrder


def order_counts() -> Select[tuple[str, str, int]]:
    return grouped_status_counts("sales", SaleOrder.status)
