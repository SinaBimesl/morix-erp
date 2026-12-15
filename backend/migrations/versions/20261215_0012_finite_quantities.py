"""Reject NaN in stock quantities and purchasing lines.

Revision ID: 0012
Revises: 0011
"""

from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_check_constraint(
        op.f("ck_stock_items_finite_balance"), "stock_items", "balance <> 'NaN'::numeric"
    )
    op.create_check_constraint(
        op.f("ck_stock_movements_finite_quantities"),
        "stock_movements",
        "delta <> 'NaN'::numeric AND balance_after <> 'NaN'::numeric",
    )
    op.create_check_constraint(
        op.f("ck_purchase_request_lines_finite_quantity"),
        "purchase_request_lines",
        "quantity <> 'NaN'::numeric",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_purchase_request_lines_finite_quantity"), "purchase_request_lines", type_="check"
    )
    op.drop_constraint(
        op.f("ck_stock_movements_finite_quantities"), "stock_movements", type_="check"
    )
    op.drop_constraint(op.f("ck_stock_items_finite_balance"), "stock_items", type_="check")
