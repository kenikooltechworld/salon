"""Tests for subscription service using a real (rollback-isolated) database session."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.pricing_plan import PricingPlan
from app.models.subscription import Subscription
from app.models.tenant import Tenant
from app.services.subscription_service import SubscriptionService


async def _create_tenant(session, *, name: str = "Test Salon") -> Tenant:
    """Create a Tenant row (required for the subscriptions.tenant_id FK)."""
    tenant = Tenant(
        id=uuid.uuid4(),
        name=name,
        subdomain=f"test-{uuid.uuid4().hex[:12]}",
        subscription_tier="trial",
        status="active",
    )
    session.add(tenant)
    await session.flush()
    return tenant


async def _get_free_plan(session) -> PricingPlan:
    result = await session.execute(select(PricingPlan).where(PricingPlan.tier_level == 0))
    return result.scalar_one()


@pytest.mark.asyncio
async def test_ensure_free_plan_creates_plan(session):
    """_ensure_free_plan should return a free plan (creating it if absent)."""
    plan = await SubscriptionService._ensure_free_plan(session, trial_days=14)
    assert plan is not None
    assert plan.tier_level == 0
    assert plan.trial_days == 14
    assert plan.is_trial_plan is True


@pytest.mark.asyncio
async def test_ensure_free_plan_existing(session):
    """_ensure_free_plan should return the existing free plan."""
    plan = await SubscriptionService._ensure_free_plan(session, trial_days=30)
    assert plan is not None
    assert plan.tier_level == 0


@pytest.mark.asyncio
async def test_create_trial_subscription(session):
    """create_trial_subscription should create a trial subscription for the tenant."""
    tenant = await _create_tenant(session)

    sub = await SubscriptionService.create_trial_subscription(session, tenant.id, trial_days=14)

    assert sub is not None
    assert sub.tenant_id == tenant.id
    assert sub.is_trial is True
    assert sub.status == "trial"
    assert sub.trial_end is not None

    # Calling again should return the existing subscription (idempotent).
    again = await SubscriptionService.create_trial_subscription(session, tenant.id, trial_days=14)
    assert again.id == sub.id


@pytest.mark.asyncio
async def test_process_expired_trials(session):
    """process_expired_trials should downgrade an expired trial to the Free plan."""
    tenant = await _create_tenant(session)
    free_plan = await _get_free_plan(session)

    now = datetime.now(timezone.utc)
    sub = Subscription(
        tenant_id=tenant.id,
        pricing_plan_id=free_plan.id,
        billing_cycle="monthly",
        current_period_start=now - timedelta(days=40),
        current_period_end=now - timedelta(days=10),
        next_billing_date=now - timedelta(days=10),
        trial_end=now - timedelta(days=1),
        is_trial=True,
        status="trial",
        subscription_status="trial",
        transaction_fee_percentage=0.0,
        trial_expiry_action_required=False,
        is_in_grace_period=False,
        failed_payment_count=0,
        auto_renew=True,
        renewal_reminders_sent={},
    )
    session.add(sub)
    await session.flush()

    await SubscriptionService.process_expired_trials(session)

    # Verify only our test tenant's subscription was downgraded.
    refreshed = await session.execute(
        select(Subscription).where(Subscription.tenant_id == tenant.id)
    )
    downgraded = refreshed.scalar_one()
    assert downgraded.status == "expired"
    assert downgraded.subscription_status == "cancelled"
    assert downgraded.is_trial is False
    assert downgraded.pricing_plan_id == free_plan.id


@pytest.mark.asyncio
async def test_process_expired_trials_none(session):
    """process_expired_trials should leave a non-expired trial untouched."""
    tenant = await _create_tenant(session)
    free_plan = await _get_free_plan(session)

    now = datetime.now(timezone.utc)
    sub = Subscription(
        tenant_id=tenant.id,
        pricing_plan_id=free_plan.id,
        billing_cycle="monthly",
        current_period_start=now,
        current_period_end=now + timedelta(days=30),
        next_billing_date=now + timedelta(days=30),
        trial_end=now + timedelta(days=14),
        is_trial=True,
        status="trial",
        subscription_status="trial",
        transaction_fee_percentage=0.0,
        trial_expiry_action_required=False,
        is_in_grace_period=False,
        failed_payment_count=0,
        auto_renew=True,
        renewal_reminders_sent={},
    )
    session.add(sub)
    await session.flush()

    await SubscriptionService.process_expired_trials(session)

    refreshed = await session.execute(
        select(Subscription).where(Subscription.tenant_id == tenant.id)
    )
    untouched = refreshed.scalar_one()
    assert untouched.status == "trial"
    assert untouched.is_trial is True


@pytest.mark.asyncio
async def test_process_expired_paid_subscriptions(session):
    """Cancelled paid access should downgrade after the current period ends."""
    tenant = await _create_tenant(session)
    free_plan = await _get_free_plan(session)
    paid_plan = PricingPlan(
        name=f"Paid-{uuid.uuid4().hex[:8]}",
        tier_level=10,
        monthly_price=1000,
        yearly_price=10000,
        currency="NGN",
        features={},
        trial_days=0,
        is_trial_plan=False,
        is_active=True,
        is_featured=False,
    )
    session.add(paid_plan)
    await session.flush()

    now = datetime.now(timezone.utc)
    subscription = Subscription(
        tenant_id=tenant.id,
        pricing_plan_id=paid_plan.id,
        billing_cycle="monthly",
        current_period_start=now - timedelta(days=60),
        current_period_end=now - timedelta(days=1),
        next_billing_date=now - timedelta(days=1),
        is_trial=False,
        status="cancelled",
        subscription_status="non_renewing",
        auto_renew=False,
    )
    tenant.subscription_tier = "paid"
    session.add(subscription)
    await session.flush()

    count = await SubscriptionService.process_expired_paid_subscriptions(session)

    assert count == 1
    assert subscription.status == "expired"
    assert subscription.subscription_status == "expired"
    assert subscription.pricing_plan_id == free_plan.id
    assert tenant.subscription_tier == "free"