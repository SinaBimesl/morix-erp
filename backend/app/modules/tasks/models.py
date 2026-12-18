import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, utcnow


class TaskAssignee(Base):
    __tablename__ = "task_assignees"
    task_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("internal_tasks.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True
    )


class Task(TimestampMixin, Base):
    __tablename__ = "internal_tasks"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'in_progress', 'completed', 'cancelled')", name="status"
        ),
        CheckConstraint("priority IN ('low', 'normal', 'high', 'urgent')", name="priority"),
        CheckConstraint("(linked_module IS NULL) = (linked_record_id IS NULL)", name="linked_pair"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    priority: Mapped[str] = mapped_column(String(10), default="normal")
    deadline: Mapped[datetime | None]
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    linked_module: Mapped[str | None] = mapped_column(String(40))
    linked_record_id: Mapped[uuid.UUID | None]
    is_archived: Mapped[bool] = mapped_column(default=False)
    assignees: Mapped[list[TaskAssignee]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )

    @property
    def assignee_ids(self) -> list[uuid.UUID]:
        return sorted(row.user_id for row in self.assignees)


class TaskNote(Base):
    __tablename__ = "task_notes"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("internal_tasks.id", ondelete="RESTRICT"), index=True
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    note: Mapped[str] = mapped_column(String(1000))
    recorded_at: Mapped[datetime] = mapped_column(default=utcnow)
