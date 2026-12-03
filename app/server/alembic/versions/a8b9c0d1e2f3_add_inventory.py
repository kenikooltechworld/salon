"""Add inventory storage for rebuild dashboard.

Revision ID: a8b9c0d1e2f3
Revises: p1q2r3s4t5, z1y2x3w4v5u6
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "a8b9c0d1e2f3"
down_revision: Union[str, Sequence[str], None] = ("p1q2r3s4t5", "z1y2x3w4v5u6")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "inventory",
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("sku", sa.String(100), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reorder_level", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("unit_cost", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("unit", sa.String(50), nullable=False, server_default="unit"),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("last_restocked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expiry_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "sku", name="uq_inventory_tenant_sku"),
    )
    op.create_index("ix_inventory_tenant_id", "inventory", ["tenant_id"], unique=False)
    op.create_index("ix_inventory_tenant_active_quantity", "inventory", ["tenant_id", "is_active", "quantity"], unique=False)

def downgrade() -> None:
    op.drop_index("ix_inventory_tenant_active_quantity", table_name="inventory")
    op.drop_index("ix_inventory_tenant_id", table_name="inventory")
    op.drop_table("inventory")
