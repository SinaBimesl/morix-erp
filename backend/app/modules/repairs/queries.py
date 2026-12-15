"""Public count projection for management reporting."""

from sqlalchemy import Select

from app.core.crud import grouped_status_counts
from app.modules.repairs.models import RepairOrder


def order_counts() -> Select[tuple[str, str, int]]:
    return grouped_status_counts("repairs", RepairOrder.status)
