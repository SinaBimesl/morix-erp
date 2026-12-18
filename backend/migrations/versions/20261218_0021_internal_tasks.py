"""Internal staff tasks with durable assignments and notes.

Revision ID: 0021
Revises: 0020
"""

from alembic import op
import sqlalchemy as sa

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "internal_tasks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.String(1000)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("priority", sa.String(10), nullable=False),
        sa.Column("deadline", sa.DateTime(timezone=True)),
        sa.Column(
            "created_by_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("linked_module", sa.String(40)),
        sa.Column("linked_record_id", sa.Uuid()),
        sa.Column("is_archived", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'in_progress', 'completed', 'cancelled')",
            name=op.f("ck_internal_tasks_status"),
        ),
        sa.CheckConstraint(
            "priority IN ('low', 'normal', 'high', 'urgent')",
            name=op.f("ck_internal_tasks_priority"),
        ),
        sa.CheckConstraint(
            "(linked_module IS NULL) = (linked_record_id IS NULL)",
            name=op.f("ck_internal_tasks_linked_pair"),
        ),
    )
    op.create_index(op.f("ix_internal_tasks_status"), "internal_tasks", ["status"])
    op.create_index(op.f("ix_internal_tasks_created_by_id"), "internal_tasks", ["created_by_id"])
    op.create_table(
        "task_assignees",
        sa.Column(
            "task_id",
            sa.Uuid(),
            sa.ForeignKey("internal_tasks.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True
        ),
    )
    op.create_table(
        "task_notes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "task_id",
            sa.Uuid(),
            sa.ForeignKey("internal_tasks.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "actor_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column("note", sa.String(1000), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_task_notes_task_id"), "task_notes", ["task_id"])


def downgrade():
    op.drop_table("task_notes")
    op.drop_table("task_assignees")
    op.drop_table("internal_tasks")
