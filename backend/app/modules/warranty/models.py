import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin


class WarrantyInquiry(TimestampMixin, Base):
    """A staff intake record for a question about warranty."""

    __tablename__ = "warranty_inquiries"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("warranty_categories.id", ondelete="RESTRICT"), index=True
    )
    summary: Mapped[str] = mapped_column(String(200))
    details: Mapped[str | None] = mapped_column(String(1000))
    is_archived: Mapped[bool] = mapped_column(default=False)


class ClaimStatus(StrEnum):
    SUBMITTED = "submitted"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class WarrantyClaim(TimestampMixin, Base):
    is_archived: Mapped[bool] = mapped_column(default=False)
    __tablename__ = "warranty_claims"
    __table_args__ = (
        CheckConstraint(
            "status IN ('submitted', 'in_review', 'approved', 'rejected')", name="status"
        ),
        CheckConstraint(
            "(reviewed_by_id IS NULL) = (status = 'submitted') "
            "AND (reviewed_at IS NULL) = (status = 'submitted')",
            name="review",
        ),
        CheckConstraint(
            "(decided_by_id IS NOT NULL) = (status IN ('approved', 'rejected')) "
            "AND (decided_at IS NOT NULL) = (status IN ('approved', 'rejected')) "
            "AND (decision_reason IS NOT NULL) = (status IN ('approved', 'rejected')) "
            "AND (decision_reason IS NULL OR length(btrim(decision_reason)) > 0)",
            name="decision",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("warranty_categories.id", ondelete="RESTRICT"), index=True
    )
    coverage_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("warranty_coverages.id", ondelete="RESTRICT"), index=True
    )
    inquiry_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("warranty_inquiries.id", ondelete="RESTRICT"), index=True
    )
    summary: Mapped[str] = mapped_column(String(200))
    details: Mapped[str | None] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(20), default=ClaimStatus.SUBMITTED, index=True)
    submitted_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )
    reviewed_at: Mapped[datetime | None]
    decided_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )
    decided_at: Mapped[datetime | None]
    decision_reason: Mapped[str | None] = mapped_column(String(200))

    def permits(self, status: ClaimStatus) -> bool:
        return (self.status == ClaimStatus.SUBMITTED and status == ClaimStatus.IN_REVIEW) or (
            self.status == ClaimStatus.IN_REVIEW
            and status in {ClaimStatus.APPROVED, ClaimStatus.REJECTED}
        )


class WarrantyCoverage(TimestampMixin, Base):
    __tablename__ = "warranty_coverages"
    __table_args__ = (
        CheckConstraint("valid_until > valid_from", name="period"),
        CheckConstraint("length(btrim(coverage)) > 0", name="coverage"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("warranty_categories.id", ondelete="RESTRICT"), index=True
    )
    item_reference: Mapped[str] = mapped_column(String(200))
    coverage: Mapped[str] = mapped_column(String(1000))
    valid_from: Mapped[datetime]
    valid_until: Mapped[datetime]
    configured_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    is_archived: Mapped[bool] = mapped_column(default=False)
