import uuid
from datetime import datetime, timedelta

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin, utcnow


class Equipment(TimestampMixin, Base):
    __tablename__ = "workshop_equipment"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    equipment_type_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("equipment_types.id", ondelete="RESTRICT"), index=True
    )
    is_active: Mapped[bool] = mapped_column(default=True)


class MaintenanceEntry(Base):
    __tablename__ = "maintenance_entries"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    equipment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workshop_equipment.id", ondelete="RESTRICT"), index=True
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("maintenance_tasks.id", ondelete="RESTRICT"), index=True
    )
    recorded_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    performed_at: Mapped[datetime] = mapped_column()
    recorded_at: Mapped[datetime] = mapped_column(default=utcnow)
    notes: Mapped[str | None] = mapped_column(String(1000))


class MaintenanceSchedule(TimestampMixin, Base):
    __tablename__ = "maintenance_schedules"
    __table_args__ = (
        UniqueConstraint("equipment_id", "task_id"),
        CheckConstraint("interval_days BETWEEN 1 AND 3650", name="interval_days"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    equipment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workshop_equipment.id", ondelete="RESTRICT"), index=True
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("maintenance_tasks.id", ondelete="RESTRICT"), index=True
    )
    interval_days: Mapped[int]
    next_due_at: Mapped[datetime] = mapped_column(index=True)
    last_performed_at: Mapped[datetime | None]
    is_active: Mapped[bool] = mapped_column(default=True)

    def record_service(self, performed_at: datetime) -> None:
        if self.last_performed_at is None or performed_at > self.last_performed_at:
            self.last_performed_at = performed_at
            self.next_due_at = performed_at + timedelta(days=self.interval_days)
