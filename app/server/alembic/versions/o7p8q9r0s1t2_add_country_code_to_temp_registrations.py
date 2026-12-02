"""Add country_code to temp_registrations.

Revision ID: o7p8q9r0s1t2
Revises: n6o7p8q9r0s1
Create Date: 2026-11-30
"""
from alembic import op
import sqlalchemy as sa

revision = "o7p8q9r0s1t2"
down_revision = "n6o7p8q9r0s1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "temp_registrations",
        sa.Column("country_code", sa.String(3), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("temp_registrations", "country_code")