"""Restrict financial currencies to the approved IRR, IRT and USD.

Existing unsupported currencies abort the upgrade for explicit reconciliation.
"""

from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_financial_records_currency"), "financial_records", type_="check")
    op.create_check_constraint(
        op.f("ck_financial_records_currency"),
        "financial_records",
        "currency IN ('IRR', 'IRT', 'USD')",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_financial_records_currency"), "financial_records", type_="check")
    op.create_check_constraint(
        op.f("ck_financial_records_currency"),
        "financial_records",
        "currency ~ '^[A-Z]{3}$'",
    )
