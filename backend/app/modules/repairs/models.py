import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, utcnow


class RepairStatus(StrEnum):
    RECEIVED = "received"
    DIAGNOSED = "diagnosed"
    APPROVED = "approved"
    IN_PROGRESS = "in_progress"
    QUALITY_CONTROL = "quality_control"
    READY_FOR_HANDOVER = "ready_for_handover"
    HANDED_OVER = "handed_over"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


_TRANSITIONS = {
    RepairStatus.RECEIVED: {RepairStatus.DIAGNOSED, RepairStatus.CANCELLED},
    RepairStatus.DIAGNOSED: {RepairStatus.APPROVED, RepairStatus.CANCELLED},
    RepairStatus.APPROVED: {RepairStatus.IN_PROGRESS, RepairStatus.CANCELLED},
    RepairStatus.IN_PROGRESS: {RepairStatus.QUALITY_CONTROL, RepairStatus.CANCELLED},
    RepairStatus.QUALITY_CONTROL: {
        RepairStatus.READY_FOR_HANDOVER,
        RepairStatus.IN_PROGRESS,
        RepairStatus.CANCELLED,
    },
    RepairStatus.READY_FOR_HANDOVER: {RepairStatus.HANDED_OVER, RepairStatus.CANCELLED},
    RepairStatus.HANDED_OVER: set(),
    RepairStatus.COMPLETED: set(),
    RepairStatus.CANCELLED: set(),
}
_STATUS_VALUES = ", ".join(f"'{status}'" for status in RepairStatus)


class RepairStageEvent(Base):
    __tablename__ = "repair_stage_events"
    __table_args__ = (
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="status"),
        CheckConstraint(f"previous_status IN ({_STATUS_VALUES})", name="previous_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("repair_orders.id", ondelete="RESTRICT"), index=True
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    previous_status: Mapped[str | None] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str | None] = mapped_column(String(1000))
    recorded_at: Mapped[datetime] = mapped_column(default=utcnow)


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
    __table_args__ = (CheckConstraint(f"status IN ({_STATUS_VALUES})", name="status"),)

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
