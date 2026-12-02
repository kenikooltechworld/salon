"""Add email_token column to subscriptions table.

Revision ID: z1y2x3w4v5u6
Revises: q1r2s3t4u6
Create Date: 2026-12-02
"""
from alembic import op
import sqlalchemy as sa

revision = "z1y2x3w4v5u6"
down_revision = "q1r2s3t4u6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "subscriptions",
        sa.Column("email_token", sa.String(length=128), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("subscriptions", "email_token")
