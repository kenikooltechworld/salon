"""Add cycle-specific Paystack plan codes."""
from alembic import op
import sqlalchemy as sa

revision = "s3t4u5v6w7x8"
down_revision = "r2s3t4u5v6w7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("pricing_plans", sa.Column("monthly_paystack_plan_code", sa.String(length=128), nullable=True))
    op.add_column("pricing_plans", sa.Column("yearly_paystack_plan_code", sa.String(length=128), nullable=True))


def downgrade() -> None:
    op.drop_column("pricing_plans", "yearly_paystack_plan_code")
    op.drop_column("pricing_plans", "monthly_paystack_plan_code")
