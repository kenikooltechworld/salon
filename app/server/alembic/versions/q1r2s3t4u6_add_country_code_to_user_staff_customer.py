"""Add country_code to user, staff, and customer models.

Revision ID: q1r2s3t4u6
Revises: o7p8q9r0s1t2
Create Date: 2026-12-02
"""
from alembic import op
import sqlalchemy as sa

revision = "q1r2s3t4u6"
down_revision = "o7p8q9r0s1t2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("country_code", sa.String(3), nullable=True))
    op.add_column("staff", sa.Column("country_code", sa.String(3), nullable=True))
    op.add_column("customers", sa.Column("country_code", sa.String(3), nullable=True))


def downgrade() -> None:
    op.drop_column("customers", "country_code")
    op.drop_column("staff", "country_code")
    op.drop_column("users", "country_code")