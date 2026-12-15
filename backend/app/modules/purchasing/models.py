import uuid
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin


class PurchaseStatus(StrEnum):
    ORDERED = "ordered"
    RECEIVED = "received"
    CANCELLED = "cancelled"


class PurchaseLine(Base):
    __tablename__ = "purchase_request_lines"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="positive_quantity"),
        CheckConstraint("(supply_id IS NULL) <> (product_id IS NULL)", name="one_reference"),
        UniqueConstraint("request_id", "supply_id", name="uq_purchase_request_lines_supply"),
        UniqueConstraint("request_id", "product_id", name="uq_purchase_request_lines_product"),
        CheckConstraint("quantity <> 'NaN'::numeric", name="finite_quantity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    request_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("purchase_requests.id", ondelete="CASCADE")
    )
    supply_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("supplies.id", ondelete="RESTRICT"), index=True
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("product_categories.id", ondelete="RESTRICT"), index=True
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 3))
    unit: Mapped[str] = mapped_column(String(32))


class PurchaseRequest(TimestampMixin, Base):
    __tablename__ = "purchase_requests"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    requested_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    notes: Mapped[str | None] = mapped_column(String(1000))
    is_cancelled: Mapped[bool] = mapped_column(default=False)
    lines: Mapped[list[PurchaseLine]] = relationship(
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by=(PurchaseLine.supply_id, PurchaseLine.product_id),
    )
    order: Mapped["PurchaseOrder | None"] = relationship(lazy="selectin", back_populates="request")

    @property
    def order_id(self) -> uuid.UUID | None:
        return self.order.id if self.order else None


class PurchaseOrder(TimestampMixin, Base):
    __tablename__ = "purchase_orders"
    __table_args__ = (
        CheckConstraint("status IN ('ordered', 'received', 'cancelled')", name="status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    request_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("purchase_requests.id", ondelete="RESTRICT"), unique=True
    )
    supplier_name: Mapped[str] = mapped_column(String(200))
    supplier_reference: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default=PurchaseStatus.ORDERED, index=True)
    request: Mapped[PurchaseRequest] = relationship(back_populates="order")

    def permits(self, status: PurchaseStatus) -> bool:
        return status == self.status or self.status == PurchaseStatus.ORDERED
