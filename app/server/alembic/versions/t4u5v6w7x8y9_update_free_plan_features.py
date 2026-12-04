"""Align Free plan features with enforced entitlements."""
import json

from alembic import op
import sqlalchemy as sa

revision = "t4u5v6w7x8y9"
down_revision = "s3t4u5v6w7x8"
branch_labels = None
depends_on = None

FREE_FEATURES = {
    "max_staff_count": 1,
    "max_clients": 100,
    "max_locations": 1,
    "sms_monthly_limit": 0,
    "has_pos": False,
    "has_api_access": False,
    "has_advanced_reports": False,
    "has_multi_location": False,
    "has_white_label": False,
    "support_level": "email",
    "includes_booking_management": True,
    "includes_client_management": True,
    "includes_mobile_access": True,
    "includes_basic_analytics": True,
}

PREVIOUS_FREE_FEATURES = {
    "max_staff_count": 1,
    "has_pos": False,
    "support_level": "email",
    "has_api_access": False,
    "has_white_label": False,
    "has_multi_location": False,
    "has_advanced_reports": False,
}


def _update_free_features(features: dict) -> None:
    op.execute(
        sa.text(
            "UPDATE pricing_plans "
            "SET features = CAST(:features AS jsonb) "
            "WHERE tier_level = 0 AND name = 'Free'"
        ).bindparams(features=json.dumps(features))
    )


def upgrade() -> None:
    _update_free_features(FREE_FEATURES)


def downgrade() -> None:
    _update_free_features(PREVIOUS_FREE_FEATURES)
