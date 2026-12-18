import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, utcnow


class WorkOrder(Base):
    __tablename__ = "workshop_work_orders"
    __table_args__ = (
        CheckConstraint("(repair_id IS NULL) <> (production_id IS NULL)", name="one_order"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    repair_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("repair_orders.id", ondelete="RESTRICT"), unique=True
    )
    production_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("production_orders.id", ondelete="RESTRICT"), unique=True
    )


class WorkAssignee(Base):
    __tablename__ = "workshop_assignees"
    work_order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workshop_work_orders.id", ondelete="RESTRICT"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True
    )


class WorkEntry(Base):
    __tablename__ = "workshop_entries"
    __table_args__ = (
        UniqueConstraint("work_order_id", "request_id"),
        CheckConstraint("kind IN ('note', 'material', 'labor')", name="kind"),
        CheckConstraint(
            "quantity IS NULL OR (quantity > 0 AND quantity <> 'NaN'::numeric)", name="quantity"
        ),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    work_order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workshop_work_orders.id", ondelete="RESTRICT"), index=True
    )
    request_id: Mapped[uuid.UUID]
    kind: Mapped[str] = mapped_column(String(10))
    note: Mapped[str] = mapped_column(String(1000))
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(18, 3))
    unit: Mapped[str | None] = mapped_column(String(32))
    stock_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stock_items.id", ondelete="RESTRICT")
    )
    staff_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    performed_at: Mapped[datetime]
    recorded_at: Mapped[datetime] = mapped_column(default=utcnow)


class WorkCost(Base):
    __tablename__ = "workshop_costs"
    __table_args__ = (
        UniqueConstraint("work_order_id", "request_id"),
        CheckConstraint("amount <> 0 AND amount <> 'NaN'::numeric", name="amount"),
        CheckConstraint("currency IN ('IRR', 'IRT', 'USD')", name="currency"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    work_order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workshop_work_orders.id", ondelete="RESTRICT"), index=True
    )
    request_id: Mapped[uuid.UUID]
    description: Mapped[str] = mapped_column(String(1000))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    currency: Mapped[str] = mapped_column(String(3))
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    recorded_at: Mapped[datetime] = mapped_column(default=utcnow)
