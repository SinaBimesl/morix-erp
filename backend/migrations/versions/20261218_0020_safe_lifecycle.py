"""Retain stock ledgers and decided warranty claims during removal.

Revision ID: 0020
Revises: 0019
"""

from alembic import op
import sqlalchemy as sa

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "stock_items",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "warranty_claims",
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.alter_column("stock_items", "is_active", server_default=None)
    op.alter_column("warranty_claims", "is_archived", server_default=None)


def downgrade():
    op.drop_column("warranty_claims", "is_archived")
    op.drop_column("stock_items", "is_active")
