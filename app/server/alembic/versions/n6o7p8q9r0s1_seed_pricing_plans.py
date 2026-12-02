"""Seed pricing plans with 6 tiers.

Revision ID: n6o7p8q9r0s1
Revises: g1h2i3j4k5l6
Create Date: 2026-11-30
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "n6o7p8q9r0s1"
down_revision = "g1h2i3j4k5l6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Free plan (tier 0) ──
    op.execute(
        sa.text("""
        INSERT INTO pricing_plans (id, name, tier_level, description, monthly_price, yearly_price, currency, features, trial_days, is_trial_plan, is_active, is_featured)
        VALUES (
            '1feb146b-36ed-4223-8152-e757647790f3',
            'Free',
            0,
            'Perfect for trying out Kenikool Salon',
            0, 0, 'NGN',
            '[\"1 staff member\", \"50 bookings/month\", \"Basic client management\", \"100 clients\", \"1 location\", \"Mobile app access\", \"Basic analytics\", \"Email support\"]'::jsonb,
            15, true, true, false
        )
        ON CONFLICT DO NOTHING;
    """)
    )

    # ── Starter plan (tier 1) — ₦10,000/month ──
    op.execute(
        sa.text("""
        INSERT INTO pricing_plans (id, name, tier_level, description, monthly_price, yearly_price, currency, features, trial_days, is_trial_plan, is_active, is_featured)
        VALUES (
            '6fcfab05-605b-40bd-8722-8d415deaa5b3',
            'Starter',
            1,
            'Perfect for small salons getting started',
            10000, 102000, 'NGN',
            '[\"Up to 3 staff members\", \"Unlimited bookings\", \"Offline POS system\", \"500 clients\", \"Client management\", \"100 SMS notifications/month\", \"Email support\", \"Mobile app access\", \"Basic analytics\", \"Custom branding\"]'::jsonb,
            15, false, true, false
        )
        ON CONFLICT DO NOTHING;
    """)
    )

    # ── Growth plan (tier 2) — ₦20,000/month ──
    op.execute(
        sa.text("""
        INSERT INTO pricing_plans (id, name, tier_level, description, monthly_price, yearly_price, currency, features, trial_days, is_trial_plan, is_active, is_featured)
        VALUES (
            'cf69f6ba-f849-42db-bf81-69c623229525',
            'Growth',
            2,
            'Perfect balance for growing salons',
            20000, 204000, 'NGN',
            '[\"Up to 5 staff members\", \"Unlimited bookings\", \"Full POS with offline mode\", \"1,000 clients\", \"Client management\", \"300 SMS notifications/month\", \"Email support\", \"Mobile app access\", \"Basic analytics\", \"Basic branding\"]'::jsonb,
            15, false, true, false
        )
        ON CONFLICT DO NOTHING;
    """)
    )

    # ── Professional plan (tier 3) — ₦35,000/month ──
    op.execute(
        sa.text("""
        INSERT INTO pricing_plans (id, name, tier_level, description, monthly_price, yearly_price, currency, features, trial_days, is_trial_plan, is_active, is_featured)
        VALUES (
            '47bbc3fd-3dff-48cd-9515-2828532375d5',
            'Professional',
            3,
            'Most popular for growing salons',
            35000, 357000, 'NGN',
            '[\"Up to 10 staff members\", \"Unlimited bookings\", \"Full POS with offline mode\", \"2,000 clients\", \"Inventory management\", \"500 SMS notifications/month\", \"Marketing campaigns\", \"Loyalty programs\", \"Advanced analytics\", \"Priority email support\", \"Custom branding\", \"Gift cards & Packages\", \"Memberships & Packages\", \"Advanced Reports\", \"Financial Reports\", \"POS Reports\", \"Integrations (Calendar, Accounting, Social, SMS)\"]'::jsonb,
            15, false, true, true
        )
        ON CONFLICT DO NOTHING;
    """)
    )

    # ── Business plan (tier 4) — ₦65,000/month ──
    op.execute(
        sa.text("""
        INSERT INTO pricing_plans (id, name, tier_level, description, monthly_price, yearly_price, currency, features, trial_days, is_trial_plan, is_active, is_featured)
        VALUES (
            '8d9f18bb-7cda-4750-a9d3-c6d2cc14c184',
            'Business',
            4,
            'For established salons with multiple locations',
            65000, 663000, 'NGN',
            '[\"Up to 25 staff members\", \"Unlimited bookings\", \"Unlimited clients\", \"Full inventory management\", \"2,000 SMS notifications/month\", \"Advanced marketing campaigns\", \"Accounting & Financial reports\", \"Package management\", \"Custom domain support\", \"Priority phone support\", \"Dedicated account manager\", \"Advanced security features\", \"Multi-Location Management\", \"Location-Specific Configuration\", \"Consolidated Reporting\", \"Resource Management (Rooms, Chairs, Equipment)\", \"Revenue Analytics\", \"Financial Reconciliation\", \"White-Label Analytics\", \"AI Chatbot\"]'::jsonb,
            15, false, true, false
        )
        ON CONFLICT DO NOTHING;
    """)
    )

    # ── Enterprise plan (tier 5) — ₦120,000/month ──
    op.execute(
        sa.text("""
        INSERT INTO pricing_plans (id, name, tier_level, description, monthly_price, yearly_price, currency, features, trial_days, is_trial_plan, is_active, is_featured)
        VALUES (
            '947ed2a5-8a0e-40dc-866a-7d0f510a0edd',
            'Enterprise',
            5,
            'For multi-location salon chains and agencies',
            120000, 1224000, 'NGN',
            '[\"Up to 50 staff members\", \"Unlimited bookings\", \"Unlimited clients\", \"3 locations\", \"Full inventory management\", \"5,000 SMS notifications/month\", \"Advanced marketing campaigns\", \"Complete accounting suite\", \"White-label booking pages\", \"Custom domain support\", \"Full API access\", \"Priority 24/7 support\", \"Custom integrations\", \"Voice assistant integration\"]'::jsonb,
            15, false, true, false
        )
        ON CONFLICT DO NOTHING;
    """)
    )


def downgrade() -> None:
    op.execute("DELETE FROM pricing_plans WHERE name IN ('Free', 'Starter', 'Growth', 'Professional', 'Business', 'Enterprise');")