"""Billing and subscription management endpoints."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.lib.deps import db_session, get_current_user, require_roles
from app.models.pricing_plan import PricingPlan
from app.models.subscription import Subscription
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.billing import BillingCancelRequest, BillingChangeCycleRequest, BillingSubscribeRequest
from app.services.paystack_service import PaystackService

router = APIRouter(prefix="/billing", tags=["billing"])


def _plan_data(plan: PricingPlan) -> dict:
    return {
        "id": str(plan.id),
        "name": plan.name,
        "tier_level": plan.tier_level,
        "description": plan.description,
        "monthly_price": plan.monthly_price,
        "yearly_price": plan.yearly_price,
        "currency": plan.currency,
        "features": plan.features or [],
        "trial_days": plan.trial_days,
        "is_trial_plan": plan.is_trial_plan,
        "is_featured": plan.is_featured,
        "monthly_available": plan.monthly_price > 0,
        "yearly_available": plan.yearly_price > 0,
    }


def _plan_code(plan: PricingPlan, cycle: str) -> str | None:
    if cycle == "yearly":
        return plan.yearly_paystack_plan_code
    return plan.monthly_paystack_plan_code or plan.paystack_plan_code


async def _start_checkout(
    *,
    session: AsyncSession,
    tenant: Tenant,
    user: User,
    plan: PricingPlan,
    cycle: str,
) -> dict:
    code = _plan_code(plan, cycle)
    amount = plan.yearly_price if cycle == "yearly" else plan.monthly_price
    if amount <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected plan has no payable price")

    email = user.email or tenant.email
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Account email is not configured")

    paystack = PaystackService()
    if not code:
        try:
            provider_plan = await paystack.create_plan(
                name=f"{plan.name} ({cycle})",
                amount_kobo=int(amount * 100),
                interval="annually" if cycle == "yearly" else "monthly",
                currency=plan.currency,
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
        code = provider_plan.get("plan_code")
        if not code:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Paystack did not return a plan code")
        if cycle == "yearly":
            plan.yearly_paystack_plan_code = code
        else:
            plan.monthly_paystack_plan_code = code
        await session.flush()
        await session.commit()

    now = datetime.now(timezone.utc)
    reference = f"sub-{uuid.uuid4().hex}"
    try:
        response = await paystack.initialize_transaction(
            email=email,
            amount_kobo=int(amount * 100),
            reference=reference,
            callback_url=f"{settings.frontend_url}/billing/callback",
            plan=code,
            metadata={
                "tenant_id": str(tenant.id),
                "pricing_plan_id": str(plan.id),
                "billing_cycle": cycle,
                "purpose": "subscription",
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    result = await session.execute(select(Subscription).where(Subscription.tenant_id == tenant.id))
    subscription = result.scalar_one_or_none()
    if subscription is None:
        free_result = await session.execute(select(PricingPlan).where(PricingPlan.tier_level == 0))
        free_plan = free_result.scalar_one_or_none()
        if free_plan is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Trial plan is not configured")
        period_end = now + timedelta(days=free_plan.trial_days or 15)
        subscription = Subscription(
            tenant_id=tenant.id,
            pricing_plan_id=free_plan.id,
            billing_cycle=cycle,
            current_period_start=now,
            current_period_end=period_end,
            next_billing_date=period_end,
            trial_end=period_end,
            is_trial=True,
            status="trial",
            subscription_status="trial",
        )
        session.add(subscription)

    subscription.renewal_reminders_sent = {
        **(subscription.renewal_reminders_sent or {}),
        "pending_checkout": {
            "reference": response.get("reference", reference),
            "pricing_plan_id": str(plan.id),
            "billing_cycle": cycle,
            "created_at": now.isoformat(),
        },
    }
    await session.commit()
    authorization_url = response.get("authorization_url")
    if not authorization_url:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Paystack did not return a checkout URL")
    return {
        "authorization_url": authorization_url,
        "reference": response.get("reference", reference),
        "plan_code": code,
    }


@router.get("/plans")
async def get_billing_plans(session: AsyncSession = Depends(db_session)):
    result = await session.execute(
        select(PricingPlan)
        .where(PricingPlan.is_active.is_(True))
        .order_by(PricingPlan.tier_level)
    )
    return {"data": {"plans": [_plan_data(plan) for plan in result.scalars().all()]}}


@router.get("/subscription")
async def get_billing_subscription(
    current_user: User = Depends(require_roles("owner", "admin")),
    session: AsyncSession = Depends(db_session),
):
    tenant_result = await session.execute(select(Tenant).where(Tenant.id == current_user.tenant_id))
    tenant = tenant_result.scalar_one_or_none()
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    result = await session.execute(
        select(Subscription, PricingPlan)
        .join(PricingPlan, PricingPlan.id == Subscription.pricing_plan_id)
        .where(Subscription.tenant_id == tenant.id)
    )
    row = result.one_or_none()
    if row is None:
        return {
            "data": {
                "subscription": None,
                "tenant_tier": tenant.subscription_tier,
                "status": tenant.status,
            }
        }

    subscription, plan = row
    return {
        "data": {
            "subscription": {
                "id": str(subscription.id),
                "plan": _plan_data(plan),
                "billing_cycle": subscription.billing_cycle,
                "status": subscription.status,
                "subscription_status": subscription.subscription_status,
                "is_trial": subscription.is_trial,
                "trial_end": subscription.trial_end.isoformat() if subscription.trial_end else None,
                "current_period_start": subscription.current_period_start.isoformat(),
                "current_period_end": subscription.current_period_end.isoformat(),
                "next_billing_date": subscription.next_billing_date.isoformat(),
                "last_payment_date": subscription.last_payment_date.isoformat() if subscription.last_payment_date else None,
                "last_payment_amount": subscription.last_payment_amount,
                "failed_payment_count": subscription.failed_payment_count,
                "auto_renew": subscription.auto_renew,
                "pending_checkout": (subscription.renewal_reminders_sent or {}).get("pending_checkout"),
            },
            "tenant_tier": tenant.subscription_tier,
            "status": tenant.status,
        }
    }


@router.post("/subscribe")
async def subscribe_billing_plan(
    data: BillingSubscribeRequest,
    current_user: User = Depends(require_roles("owner", "admin")),
    session: AsyncSession = Depends(db_session),
):
    tenant_result = await session.execute(select(Tenant).where(Tenant.id == current_user.tenant_id))
    tenant = tenant_result.scalar_one_or_none()
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    try:
        plan_id = uuid.UUID(data.pricing_plan_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid pricing plan id") from exc
    plan = await session.get(PricingPlan, plan_id)
    if plan is None or not plan.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pricing plan not found")
    checkout = await _start_checkout(
        session=session, tenant=tenant, user=current_user, plan=plan, cycle=data.billing_cycle
    )
    return {"data": checkout}


@router.post("/cancel")
async def cancel_subscription(
    data: BillingCancelRequest,
    current_user: User = Depends(require_roles("owner", "admin")),
    session: AsyncSession = Depends(db_session),
):
    result = await session.execute(select(Subscription).where(Subscription.tenant_id == current_user.tenant_id))
    subscription = result.scalar_one_or_none()
    if subscription is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No subscription found")
    if not subscription.paystack_subscription_id or not subscription.email_token:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This subscription cannot be cancelled through Paystack")

    try:
        await PaystackService().disable_subscription(
            code=subscription.paystack_subscription_id,
            token=subscription.email_token,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    subscription.auto_renew = False
    subscription.canceled_at = datetime.now(timezone.utc)
    subscription.subscription_status = "cancelled" if data.immediate else "non_renewing"
    if data.immediate:
        subscription.status = "cancelled"
    await session.commit()
    return {
        "data": {
            "status": subscription.subscription_status,
            "access_until": subscription.current_period_end.isoformat(),
            "message": "Subscription cancelled immediately." if data.immediate else "Subscription will not renew. Access continues until the current period ends.",
        }
    }


@router.post("/change-cycle")
async def change_billing_cycle(
    data: BillingChangeCycleRequest,
    current_user: User = Depends(require_roles("owner", "admin")),
    session: AsyncSession = Depends(db_session),
):
    tenant_result = await session.execute(select(Tenant).where(Tenant.id == current_user.tenant_id))
    tenant = tenant_result.scalar_one_or_none()
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    sub_result = await session.execute(select(Subscription).where(Subscription.tenant_id == tenant.id))
    subscription = sub_result.scalar_one_or_none()
    if subscription is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No subscription found")

    plan_id = data.pricing_plan_id or str(subscription.pricing_plan_id)
    try:
        parsed_plan_id = uuid.UUID(plan_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid pricing plan id") from exc
    plan = await session.get(PricingPlan, parsed_plan_id)
    if plan is None or not plan.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pricing plan not found")
    checkout = await _start_checkout(
        session=session, tenant=tenant, user=current_user, plan=plan, cycle=data.billing_cycle
    )
    return {"data": {**checkout, "status": "checkout_required", "new_cycle": data.billing_cycle}}
