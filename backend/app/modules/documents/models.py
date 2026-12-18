import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin, utcnow


class InvoiceTemplate(TimestampMixin, Base):
    __tablename__ = "invoice_templates"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200))
    version: Mapped[int] = mapped_column(default=1)
    is_archived: Mapped[bool] = mapped_column(default=False)


class TemplateVersion(Base):
    __tablename__ = "invoice_template_versions"
    __table_args__ = (UniqueConstraint("template_id", "version"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    template_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invoice_templates.id", ondelete="RESTRICT"), index=True
    )
    version: Mapped[int]
    layout: Mapped[list[dict]] = mapped_column(JSONB)
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    recorded_at: Mapped[datetime] = mapped_column(default=utcnow)


class InvoicePresentation(TimestampMixin, Base):
    __tablename__ = "invoice_presentations"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    record_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("financial_records.id", ondelete="RESTRICT"), unique=True
    )
    revision: Mapped[int]
    template_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("invoice_template_versions.id", ondelete="RESTRICT")
    )
    layout: Mapped[list[dict]] = mapped_column(JSONB)
