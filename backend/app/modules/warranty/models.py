import uuid

from sqlalchemy import ForeignKey, String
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
