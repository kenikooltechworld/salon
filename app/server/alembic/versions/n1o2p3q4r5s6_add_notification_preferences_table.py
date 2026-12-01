"""Add notification_preferences table.

Revision ID: n1o2p3q4r5s6
Revises: m9n0o1p2q3r4
Create Date: 2026-12-01
"""
from alembic import op
import sqlalchemy as sa


revision = "n1o2p3q4r5s6"
down_revision = "m9n0o1p2q3r4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("recipient_id", sa.UUID(), nullable=False),
        sa.Column("recipient_type", sa.String(length=32), nullable=False, server_default="user"),
        sa.Column("notification_type", sa.String(length=64), nullable=False),
        sa.Column("channel", sa.String(length=16), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "recipient_id", "recipient_type", "notification_type", "channel",
            name="uq_notification_pref_recipient_type",
        ),
    )
    op.create_index(op.f("ix_notification_preferences_tenant_id"), "notification_preferences", ["tenant_id"])
    op.create_index(op.f("ix_notification_preferences_recipient_id"), "notification_preferences", ["recipient_id"])
    op.create_index(op.f("ix_notification_preferences_notification_type"), "notification_preferences", ["notification_type"])
    op.create_index(op.f("ix_notification_preferences_channel"), "notification_preferences", ["channel"])


def downgrade() -> None:
    op.drop_index(op.f("ix_notification_preferences_channel"), table_name="notification_preferences")
    op.drop_index(op.f("ix_notification_preferences_notification_type"), table_name="notification_preferences")
    op.drop_index(op.f("ix_notification_preferences_recipient_id"), table_name="notification_preferences")
    op.drop_index(op.f("ix_notification_preferences_tenant_id"), table_name="notification_preferences")
    op.drop_table("notification_preferences")
