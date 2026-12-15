from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, utcnow

MAX_AMOUNT = Decimal("99999999999999.9999")
AMOUNT_TYPE = Numeric(18, 4)
POSITIVE_AMOUNT = "amount > 0 AND amount <= 99999999999999.9999"


class RecordKind(StrEnum):
    INVOICE = "invoice"
    EXPENSE = "expense"
    INCOME = "income"


class RecordStatus(StrEnum):
    DRAFT = "draft"
    OPEN = "open"
    VOID = "void"


class FinancialRecord(TimestampMixin, Base):
    __tablename__ = "financial_records"
    __table_args__ = (
        CheckConstraint("kind IN ('invoice', 'expense', 'income')", name="kind"),
        CheckConstraint("status IN ('draft', 'open', 'void')", name="status"),
        CheckConstraint("currency IN ('IRR', 'IRT', 'USD')", name="currency"),
        CheckConstraint("(kind = 'invoice') = (customer_id IS NOT NULL)", name="customer"),
        CheckConstraint(POSITIVE_AMOUNT, name="amount"),
        CheckConstraint(
            "paid_amount BETWEEN 0 AND amount AND (status = 'open' OR paid_amount = 0)",
            name="paid_amount",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String(10), index=True)
    status: Mapped[str] = mapped_column(String(10), default=RecordStatus.DRAFT, index=True)
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    currency: Mapped[str] = mapped_column(String(3))
    description: Mapped[str] = mapped_column(String(200))
    reference: Mapped[str | None] = mapped_column(String(200))
    amount: Mapped[Decimal] = mapped_column(AMOUNT_TYPE)
    paid_amount: Mapped[Decimal] = mapped_column(AMOUNT_TYPE, default=Decimal(0))
    created_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    lines: Mapped[list[InvoiceLine]] = relationship(
        cascade="all, delete-orphan", order_by="InvoiceLine.position", lazy="selectin"
    )

    @property
    def balance(self) -> Decimal:
        return self.amount - self.paid_amount if self.status != RecordStatus.VOID else Decimal(0)

    def permits(self, status: RecordStatus) -> bool:
        return (self.status == RecordStatus.DRAFT and status == RecordStatus.OPEN) or (
            self.status != RecordStatus.VOID
            and status == RecordStatus.VOID
            and not self.paid_amount
        )


class InvoiceLine(Base):
    __tablename__ = "finance_invoice_lines"
    __table_args__ = (
        CheckConstraint(POSITIVE_AMOUNT, name="amount"),
        CheckConstraint("position BETWEEN 1 AND 100", name="position"),
    )

    record_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("financial_records.id", ondelete="RESTRICT"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    description: Mapped[str] = mapped_column(String(200))
    amount: Mapped[Decimal] = mapped_column(AMOUNT_TYPE)


class Payment(Base):
    __tablename__ = "finance_payments"
    __table_args__ = (
        UniqueConstraint("record_id", "request_id", name="uq_finance_payments_request"),
        UniqueConstraint("record_id", "id", name="uq_finance_payments_record_and_id"),
        ForeignKeyConstraint(
            ["record_id", "reverses_id"],
            ["finance_payments.record_id", "finance_payments.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint(POSITIVE_AMOUNT, name="amount"),
        CheckConstraint(
            "(reverses_id IS NULL AND reason IS NULL) OR "
            "(reverses_id IS NOT NULL AND reverses_id <> id AND reason IS NOT NULL "
            "AND length(btrim(reason)) > 0)",
            name="reversal_reason",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    record_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("financial_records.id", ondelete="RESTRICT"), index=True
    )
    request_id: Mapped[uuid.UUID]
    amount: Mapped[Decimal] = mapped_column(AMOUNT_TYPE)
    reverses_id: Mapped[uuid.UUID | None] = mapped_column(unique=True)
    reason: Mapped[str | None] = mapped_column(String(200))
    reference: Mapped[str | None] = mapped_column(String(200))
    effective_at: Mapped[datetime | None]
    recorded_at: Mapped[datetime] = mapped_column(default=utcnow)
    recorded_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
