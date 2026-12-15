import uuid
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin


class RepairStatus(StrEnum):
    RECEIVED = "received"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


_TRANSITIONS = {
    RepairStatus.RECEIVED: {RepairStatus.IN_PROGRESS, RepairStatus.CANCELLED},
    RepairStatus.IN_PROGRESS: {RepairStatus.COMPLETED, RepairStatus.CANCELLED},
    RepairStatus.COMPLETED: set(),
    RepairStatus.CANCELLED: set(),
}


class RepairOrderService(Base):
    __tablename__ = "repair_order_services"

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("repair_orders.id", ondelete="CASCADE"), primary_key=True
    )
    service_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("repair_services.id", ondelete="RESTRICT"), primary_key=True, index=True
    )


class RepairOrder(TimestampMixin, Base):
    __tablename__ = "repair_orders"
    __table_args__ = (
        CheckConstraint(
            "status IN ('received', 'in_progress', 'completed', 'cancelled')", name="status"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    item_type_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("repair_item_types.id", ondelete="RESTRICT"), index=True
    )
    item_description: Mapped[str] = mapped_column(String(200))
    reported_issue: Mapped[str] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(20), default=RepairStatus.RECEIVED, index=True)

    services: Mapped[list[RepairOrderService]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )

    @property
    def service_ids(self) -> list[uuid.UUID]:
        return sorted(row.service_id for row in self.services)

    @property
    def is_open(self) -> bool:
        return bool(_TRANSITIONS[RepairStatus(self.status)])

    def permits(self, status: RepairStatus) -> bool:
        return status == self.status or status in _TRANSITIONS[RepairStatus(self.status)]

    def set_services(self, ids: set[uuid.UUID]) -> None:
        missing = ids - set(self.service_ids)
        self.services = [row for row in self.services if row.service_id in ids]
        self.services.extend(
            RepairOrderService(service_id=service_id) for service_id in sorted(missing)
        )
