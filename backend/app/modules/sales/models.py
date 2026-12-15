import uuid
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin


class SaleStatus(StrEnum):
    OPEN = "open"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"


class SaleLine(Base):
    __tablename__ = "sales_order_lines"
    __table_args__ = (CheckConstraint("quantity > 0", name="positive_quantity"),)

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sales_orders.id", ondelete="CASCADE"), primary_key=True
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_categories.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
    quantity: Mapped[int]


class SaleOrder(TimestampMixin, Base):
    __tablename__ = "sales_orders"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'fulfilled', 'cancelled')", name="status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[str] = mapped_column(String(20), default=SaleStatus.OPEN, index=True)
    notes: Mapped[str | None] = mapped_column(String(1000))
    lines: Mapped[list[SaleLine]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by=SaleLine.product_id
    )

    def permits(self, status: SaleStatus) -> bool:
        return status == self.status or self.status == SaleStatus.OPEN
