"""Feature gating dependencies for plan-tier access control."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.lib.deps import db_session, get_current_user, require_roles
from app.models.notification import Notification
from app.models.pricing_plan import PricingPlan
from app.models.staff import Staff
from app.models.subscription import Subscription
from app.models.tenant import Tenant
from app.models.user import User

FREE_TIER = 0

DEAD_SUBSCRIPTION_STATUSES = {"cancelled", "expired", "completed"}

TIER_NAMES = {
    0: "Free",
    1: "Starter",
    2: "Growth",
    3: "Professional",
    4: "Business",
    5: "Enterprise",
}

TIER_LEVEL_BY_NAME = {
    "free": 0,
    "trial": 0,
    "starter": 1,
    "growth": 2,
    "professional": 3,
    "business": 4,
    "enterprise": 5,
}

HARD_FEATURE_TIERS: dict[str, int] = {
    "pos": 1,
    "pos.transactions": 1,
    "pos.carts": 1,
    "pos.discounts": 1,
    "pos.receipts": 1,
    "pos.refunds": 1,
    "pos.commissions": 1,
    "pos.reports": 1,
    "invoices": 1,
    "payments": 1,
    "integrations": 3,
    "reports.advanced": 3,
    "financial_reports": 3,
    "locations": 4,
    "white_label": 5,
}

SOFT_LIMIT_KEYS: dict[str, str] = {
    "staff": "max_staff_count",
    "sms": "sms_monthly_limit",
    "clients": "max_clients",
    "locations": "max_locations",
}

TIER_DEFAULT_LIMITS: dict[int, dict[str, int | None]] = {
    0: {"max_staff_count": 1, "sms_monthly_limit": 0, "max_clients": 100, "max_locations": 1},
    1: {"max_staff_count": 3, "sms_monthly_limit": 100, "max_clients": 500, "max_locations": 1},
    2: {"max_staff_count": 5, "sms_monthly_limit": 300, "max_clients": 1000, "max_locations": 1},
    3: {"max_staff_count": 10, "sms_monthly_limit": 500, "max_clients": 2000, "max_locations": 1},
    4: {"max_staff_count": 25, "sms_monthly_limit": 2000, "max_clients": None, "max_locations": 2},
    5: {"max_staff_count": 50, "sms_monthly_limit": 5000, "max_clients": None, "max_locations": 3},
}


async def get_tenant_tier_level(session: AsyncSession, tenant_id: uuid.UUID) -> int:
    tenant_result = await session.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = tenant_result.scalar_one_or_none()
    tier_level = TIER_LEVEL_BY_NAME.get((tenant.subscription_tier or "trial").lower(), FREE_TIER) if tenant else FREE_TIER

    subscription_result = await session.execute(select(Subscription).where(Subscription.tenant_id == tenant_id))
    subscription = subscription_result.scalar_one_or_none()
    if subscription is not None:
        if subscription.status in DEAD_SUBSCRIPTION_STATUSES:
            tier_level = FREE_TIER
        elif subscription.pricing_plan_id is not None:
            plan = await session.get(PricingPlan, subscription.pricing_plan_id)
            if plan is not None:
                tier_level = int(plan.tier_level or FREE_TIER)
    return tier_level


async def get_current_plan(session: AsyncSession, tenant_id: uuid.UUID) -> PricingPlan | None:
    subscription_result = await session.execute(select(Subscription).where(Subscription.tenant_id == tenant_id))
    subscription = subscription_result.scalar_one_or_none()
    if subscription is not None and subscription.pricing_plan_id is not None:
        return await session.get(PricingPlan, subscription.pricing_plan_id)
    return None


async def check_hard_gate(session: AsyncSession, tenant_id: uuid.UUID, feature: str) -> None:
    tier_level = await get_tenant_tier_level(session, tenant_id)
    required_level = HARD_FEATURE_TIERS.get(feature)
    if required_level is None or tier_level >= required_level:
        return
    current_tier_name = TIER_NAMES.get(tier_level, "Free")
    required_tier_name = TIER_NAMES.get(required_level, "Starter")
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Feature '{feature}' requires a {required_tier_name} plan or higher. Current plan: {current_tier_name}.",
    )


async def check_soft_gate(session: AsyncSession, tenant_id: uuid.UUID, feature: str, tier_level: int) -> None:
    limit_key = SOFT_LIMIT_KEYS.get(feature)
    if limit_key is None:
        return

    limit_raw = (TIER_DEFAULT_LIMITS.get(tier_level) or {}).get(limit_key, None)
    limit = None if limit_raw is None else int(limit_raw)
    plan = await get_current_plan(session, tenant_id)
    if plan is not None and isinstance(plan.features, dict):
        configured = plan.features.get(limit_key)
        if isinstance(configured, (int, float)) and int(configured) > 0:
            limit = int(configured)

    if limit_key == "max_staff_count":
        count_result = await session.execute(select(func.count(Staff.id)).where(Staff.tenant_id == tenant_id))
        count = int(count_result.scalar() or 0)
    elif limit_key == "sms_monthly_limit":
        month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        count_result = await session.execute(
            select(func.count(Notification.id)).where(
                Notification.tenant_id == tenant_id,
                Notification.channel == "sms",
                Notification.created_at >= month_start,
            )
        )
        count = int(count_result.scalar() or 0)
    elif limit_key == "max_clients":
        from app.models.customer import Customer

        count_result = await session.execute(select(func.count(Customer.id)).where(Customer.tenant_id == tenant_id))
        count = int(count_result.scalar() or 0)
    elif limit_key == "max_locations":
        count = 1
    else:
        count = 0

    if limit is not None and count >= limit:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Limit reached for '{feature}': {count}/{limit}. Upgrade your plan to increase this limit.",
        )


def require_plan_access(feature: str, roles: tuple[str, ...] | None = None):
    user_dependency = require_roles(*roles) if roles else get_current_user

    async def _dep(
        current_user: User = Depends(user_dependency),
        session: AsyncSession = Depends(db_session),
    ) -> User:
        await check_hard_gate(session, current_user.tenant_id, feature)
        tier_level = await get_tenant_tier_level(session, current_user.tenant_id)
        await check_soft_gate(session, current_user.tenant_id, feature, tier_level)
        return current_user

    return _dep
