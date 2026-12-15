"""Allow purchase requests for catalog parts and accessories.

Revision ID: 0013
Revises: 0012
"""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

TABLE = "purchase_request_lines"


def upgrade() -> None:
    op.add_column(TABLE, sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()")))
    op.alter_column(TABLE, "id", nullable=False, server_default=None)
    op.drop_constraint(op.f("pk_purchase_request_lines"), TABLE, type_="primary")
    op.create_primary_key(op.f("pk_purchase_request_lines"), TABLE, ["id"])
    op.alter_column(TABLE, "supply_id", nullable=True)
    op.add_column(TABLE, sa.Column("product_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("ix_purchase_request_lines_product_id"), TABLE, ["product_id"])
    op.create_foreign_key(
        op.f("fk_purchase_request_lines_product_id_product_categories"),
        TABLE,
        "product_categories",
        ["product_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_unique_constraint(
        "uq_purchase_request_lines_supply", TABLE, ["request_id", "supply_id"]
    )
    op.create_unique_constraint(
        "uq_purchase_request_lines_product", TABLE, ["request_id", "product_id"]
    )
    op.create_check_constraint(
        op.f("ck_purchase_request_lines_one_reference"),
        TABLE,
        "(supply_id IS NULL) <> (product_id IS NULL)",
    )


def downgrade() -> None:
    # Setting NOT NULL fails atomically when newer product lines exist.
    op.alter_column(TABLE, "supply_id", nullable=False)
    op.drop_constraint(op.f("ck_purchase_request_lines_one_reference"), TABLE, type_="check")
    op.drop_constraint("uq_purchase_request_lines_product", TABLE, type_="unique")
    op.drop_constraint("uq_purchase_request_lines_supply", TABLE, type_="unique")
    op.drop_index(op.f("ix_purchase_request_lines_product_id"), table_name=TABLE)
    op.drop_column(TABLE, "product_id")
    op.drop_constraint(op.f("pk_purchase_request_lines"), TABLE, type_="primary")
    op.create_primary_key(op.f("pk_purchase_request_lines"), TABLE, ["request_id", "supply_id"])
    op.drop_column(TABLE, "id")
