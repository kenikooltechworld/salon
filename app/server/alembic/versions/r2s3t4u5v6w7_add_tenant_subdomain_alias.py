"""Add tenant subdomain alias table for redirect support.

Revision ID: r2s3t4u5v6w7
Revises: a8b9c0d1e2f3
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "r2s3t4u5v6w7"
down_revision: Union[str, Sequence[str], None] = "a8b9c0d1e2f3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tenant_subdomain_aliases",
        sa.Column("old_subdomain", sa.String(63), nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("old_subdomain", name="uq_tenant_subdomain_alias_old_subdomain"),
    )
    op.create_index("ix_tenant_subdomain_aliases_tenant_id", "tenant_subdomain_aliases", ["tenant_id"], unique=False)
    op.create_index("ix_tenant_subdomain_aliases_old_subdomain", "tenant_subdomain_aliases", ["old_subdomain"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_tenant_subdomain_aliases_old_subdomain", table_name="tenant_subdomain_aliases")
    op.drop_index("ix_tenant_subdomain_aliases_tenant_id", table_name="tenant_subdomain_aliases")
    op.drop_table("tenant_subdomain_aliases")