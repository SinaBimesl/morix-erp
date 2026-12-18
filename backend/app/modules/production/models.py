import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin, utcnow

REPAIR_ONLY_GUITAR_CODES = {"classical-guitar", "acoustic-guitar"}

# Confirmed families and named variants from Production in the source.
# Parts and accessories are additionally eligible by catalog ancestry.
MANUFACTURED_PRODUCT_CODES = {
    "electric-guitar",
    "bass-guitar",
    *(f"electric-guitar-{n}-string" for n in (6, 7, 8)),
    *(f"bass-guitar-{n}-string" for n in (4, 5, 6)),
    "amplifier",
    "amplifier-rg10",
    "guitar-preamp",
    "bass-guitar-preamp",
    "bass-guitar-preamp-passive",
    "bass-guitar-preamp-bartolini",
    "electric-guitar-preamp",
    "electric-guitar-preamp-active",
}


class ProductionStatus(StrEnum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


_TRANSITIONS = {
    ProductionStatus.PLANNED: {ProductionStatus.IN_PROGRESS, ProductionStatus.CANCELLED},
    ProductionStatus.IN_PROGRESS: {ProductionStatus.COMPLETED, ProductionStatus.CANCELLED},
    ProductionStatus.COMPLETED: set(),
    ProductionStatus.CANCELLED: set(),
}


class ProductionOrder(TimestampMixin, Base):
    __tablename__ = "production_orders"
    __table_args__ = (
        CheckConstraint(
            "status IN ('planned', 'in_progress', 'completed', 'cancelled')", name="status"
        ),
        CheckConstraint("quantity > 0", name="positive_quantity"),
        CheckConstraint(
            "completed_quantity >= 0 AND completed_quantity <= quantity", name="progress_bounds"
        ),
        CheckConstraint(
            "status <> 'completed' OR completed_quantity = quantity", name="complete_quantity"
        ),
        CheckConstraint("status <> 'planned' OR completed_quantity = 0", name="planned_quantity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_categories.id", ondelete="RESTRICT"), index=True
    )
    quantity: Mapped[int]
    completed_quantity: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(String(20), default=ProductionStatus.PLANNED, index=True)
    notes: Mapped[str | None] = mapped_column(String(1000))

    def permits(self, status: ProductionStatus, completed_quantity: int) -> bool:
        if status != self.status and status not in _TRANSITIONS[ProductionStatus(self.status)]:
            return False
        if not self.completed_quantity <= completed_quantity <= self.quantity:
            return False
        if self.status == ProductionStatus.COMPLETED or status == ProductionStatus.CANCELLED:
            return completed_quantity == self.completed_quantity
        if status == ProductionStatus.PLANNED:
            return completed_quantity == 0
        if status == ProductionStatus.COMPLETED:
            return completed_quantity == self.quantity
        return True


class ProductionStageEvent(Base):
    __tablename__ = "production_stage_events"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("production_orders.id", ondelete="RESTRICT"), index=True
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    previous_status: Mapped[str | None] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    completed_quantity: Mapped[int]
    recorded_at: Mapped[datetime] = mapped_column(default=utcnow)
