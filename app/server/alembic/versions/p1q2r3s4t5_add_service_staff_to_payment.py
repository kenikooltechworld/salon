"""Add service_id and staff_id to Payment model.

Revision ID: p1q2r3s4t5
Revises: m9n0o1p2q3r4
Create Date: 2026-12-01
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "p1q2r3s4t5"
down_revision: Union[str, Sequence[str], None] = "n1o2p3q4r5s6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "payments",
        sa.Column(
            "service_id",
            sa.UUID(),
            sa.ForeignKey("services.id"),
            nullable=True,
            index=True,
        ),
    )
    op.add_column(
        "payments",
        sa.Column(
            "staff_id",
            sa.UUID(),
            sa.ForeignKey("staff.id"),
            nullable=True,
            index=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("payments", "staff_id")
    op.drop_column("payments", "service_id")