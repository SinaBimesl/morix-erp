import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin, utcnow

MAX_BALANCE = Decimal("999999999999999.999")


class StockItem(TimestampMixin, Base):
    __tablename__ = "stock_items"
    __table_args__ = (
        CheckConstraint(
            "(supply_id IS NULL) <> (product_id IS NULL)", name="one_catalog_reference"
        ),
        CheckConstraint("balance >= 0", name="nonnegative_balance"),
        CheckConstraint("balance <> 'NaN'::numeric", name="finite_balance"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    supply_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("supplies.id", ondelete="RESTRICT"), unique=True
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("product_categories.id", ondelete="RESTRICT"), unique=True
    )
    is_active: Mapped[bool] = mapped_column(default=True)
    unit: Mapped[str] = mapped_column(String(32))
    balance: Mapped[Decimal] = mapped_column(Numeric(18, 3), default=Decimal("0.000"))


class StockMovement(Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        UniqueConstraint("item_id", "request_id"),
        CheckConstraint("delta <> 0", name="nonzero_delta"),
        CheckConstraint("balance_after >= 0", name="nonnegative_balance"),
        CheckConstraint(
            "delta <> 'NaN'::numeric AND balance_after <> 'NaN'::numeric", name="finite_quantities"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_items.id", ondelete="RESTRICT"), index=True
    )
    request_id: Mapped[uuid.UUID]
    delta: Mapped[Decimal] = mapped_column(Numeric(18, 3))
    balance_after: Mapped[Decimal] = mapped_column(Numeric(18, 3))
    reason: Mapped[str] = mapped_column(String(200))
    recorded_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    recorded_at: Mapped[datetime] = mapped_column(default=utcnow)
