"""Subscription service for managing subscription lifecycle."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pricing_plan import PricingPlan
from app.models.subscription import Subscription
from app.models.tenant import Tenant

logger = logging.getLogger(__name__)

DEFAULT_FREE_FEATURES = {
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


class SubscriptionService:
    @staticmethod
    async def _ensure_free_plan(session: AsyncSession, trial_days: int) -> PricingPlan:
        result = await session.execute(select(PricingPlan).where(PricingPlan.tier_level == 0))
        plan = result.scalar_one_or_none()
        if plan:
            plan.features = dict(DEFAULT_FREE_FEATURES)
            if trial_days and plan.trial_days != trial_days:
                plan.trial_days = trial_days
                plan.is_trial_plan = True
            await session.flush()
            return plan

        plan = PricingPlan(
            name="Free",
            tier_level=0,
            description="Free trial plan",
            monthly_price=0.0,
            yearly_price=0.0,
            currency="NGN",
            features=dict(DEFAULT_FREE_FEATURES),
            trial_days=trial_days,
            is_trial_plan=True,
            is_active=True,
            is_featured=False,
        )
        session.add(plan)
        await session.flush()
        return plan

    @staticmethod
    async def create_trial_subscription(session: AsyncSession, tenant_id, trial_days: int = 30) -> Subscription:
        existing = await session.execute(select(Subscription).where(Subscription.tenant_id == tenant_id))
        sub = existing.scalar_one_or_none()
        if sub:
            logger.info("Subscription already exists for tenant %s", tenant_id)
            return sub

        free_plan = await SubscriptionService._ensure_free_plan(session, trial_days)
        now = datetime.now(timezone.utc)
        trial_end = now + timedelta(days=trial_days)

        sub = Subscription(
            tenant_id=tenant_id,
            pricing_plan_id=free_plan.id,
            billing_cycle="monthly",
            current_period_start=now,
            current_period_end=trial_end,
            next_billing_date=trial_end,
            trial_end=trial_end,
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
        logger.info("Trial subscription created for tenant %s", tenant_id)
        return sub

    @staticmethod
    async def process_expired_trials(session: AsyncSession) -> int:
        """Find and downgrade expired trial subscriptions to Free plan.

        Trials that have passed their trial_end date and have not been converted
        to an active paid subscription are downgraded to the Free plan.
        Returns the number of subscriptions downgraded.
        """
        now = datetime.now(timezone.utc)
        result = await session.execute(
            select(Subscription)
            .where(Subscription.is_trial.is_(True))
            .where(Subscription.trial_end < now)
            .where(Subscription.status.in_(["trial", "active", "past_due"]))
        )
        expired_subs = result.scalars().all()
        if not expired_subs:
            return 0

        free_plan = await SubscriptionService._ensure_free_plan(session, trial_days=0)
        count = 0
        for sub in expired_subs:
            sub.status = "expired"
            sub.subscription_status = "cancelled"
            sub.is_trial = False
            sub.pricing_plan_id = free_plan.id
            sub.trial_expiry_action_required = False
            count += 1

            tenant_result = await session.execute(select(Tenant).where(Tenant.id == sub.tenant_id))
            tenant = tenant_result.scalar_one_or_none()
            if tenant is not None:
                tenant.subscription_tier = "free"

        await session.flush()
        logger.info("Auto-downgraded %d expired trial subscription(s) to Free", count)
        return count

    @staticmethod
    async def process_expired_paid_subscriptions(session: AsyncSession) -> int:
        """Downgrade cancelled subscriptions once their paid access period ends."""
        now = datetime.now(timezone.utc)
        result = await session.execute(
            select(Subscription)
            .where(Subscription.is_trial.is_(False))
            .where(Subscription.subscription_status.in_(["non_renewing", "cancelled"]))
            .where(Subscription.status.in_(["active", "cancelled", "past_due"]))
            .where(Subscription.current_period_end < now)
        )
        expired_subscriptions = result.scalars().all()
        if not expired_subscriptions:
            return 0

        free_plan = await SubscriptionService._ensure_free_plan(session, trial_days=0)
        count = 0
        for subscription in expired_subscriptions:
            subscription.status = "expired"
            subscription.subscription_status = "expired"
            subscription.auto_renew = False
            subscription.pricing_plan_id = free_plan.id

            tenant_result = await session.execute(select(Tenant).where(Tenant.id == subscription.tenant_id))
            tenant = tenant_result.scalar_one_or_none()
            if tenant is not None:
                tenant.subscription_tier = "free"
            count += 1

        await session.flush()
        logger.info("Downgraded %d expired paid subscription(s) to Free", count)
        return count

    @staticmethod
    async def process_expired_trial(session: AsyncSession, tenant_id) -> bool:
        """Check a single tenant's trial status and downgrade to Free if expired.

        Returns True if the tenant was downgraded, False otherwise.
        """
        result = await session.execute(select(Subscription).where(Subscription.tenant_id == tenant_id))
        sub = result.scalar_one_or_none()
        if sub is None or not sub.is_trial:
            return False

        now = datetime.now(timezone.utc)
        if sub.trial_end is None or sub.trial_end >= now:
            return False

        if sub.status not in {"trial", "active", "past_due"}:
            return False

        free_plan = await SubscriptionService._ensure_free_plan(session, trial_days=0)
        sub.status = "expired"
        sub.subscription_status = "cancelled"
        sub.is_trial = False
        sub.pricing_plan_id = free_plan.id
        sub.trial_expiry_action_required = False

        tenant_result = await session.execute(select(Tenant).where(Tenant.id == sub.tenant_id))
        tenant = tenant_result.scalar_one_or_none()
        if tenant is not None:
            tenant.subscription_tier = "free"

        await session.flush()
        logger.info("Auto-downgraded tenant %s trial to Free", tenant_id)
        return True
