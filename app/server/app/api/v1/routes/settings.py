"""Tenant settings and dashboard endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.lib.deps import db_session, get_current_user
from app.models.appointment import Appointment
from app.models.customer import Customer
from app.models.pricing_plan import PricingPlan
from app.models.subscription import Subscription
from app.schemas.auth import TenantRead
from app.schemas.tenant_settings import (
    BillingSubscribeRequest,
    BillingCancelRequest,
    BillingChangeCycleRequest,
    CommissionSettingsSchema,
    FinancialConfigSchema,
    OperationalConfigSchema,
    TenantSettingsSchema,
    default_commission_settings,
    default_financial_config,
    default_operational_config,
)
from app.services.tenant_service import TenantService
from app.services.tenant_settings_service import (
    commission_settings_payload,
    financial_settings_payload,
    operational_settings_payload,
    reset_tenant_settings,
    tenant_settings_payload_async,
    update_commission_settings,
    update_financial_settings,
    update_operational_settings,
    update_tenant_settings,
)
from app.services.paystack_service import PaystackService
from app.config import settings

router = APIRouter(tags=["settings", "owner-dashboard"])


def _require_owner(user: User) -> None:
    if user.role not in {"owner", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")


@router.get("/settings")
async def get_settings(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return await tenant_settings_payload_async(session, tenant)


@router.put("/settings")
async def update_settings(
    data: TenantSettingsSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_owner(current_user)
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return await update_tenant_settings(session, tenant, data.model_dump())


@router.post("/settings/reset")
async def reset_settings(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    _require_owner(current_user)
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return await reset_tenant_settings(session, tenant)


@router.get("/billing/plans")
async def get_billing_plans():
    """List all active pricing plans (single source of truth for plan pricing)."""
    from sqlalchemy import select

    engine_deps_init_done = False
    from app.db import get_session_factory, init_engine
    init_engine()
    factory = get_session_factory()
    if factory is None:
        raise HTTPException(status_code=500, detail="Database not configured")

    async with factory() as session:
        result = await session.execute(
            select(PricingPlan).where(PricingPlan.is_active == True).order_by(PricingPlan.tier_level)  # noqa: E712
        )
        plans = result.scalars().all()

    return {
        "data": {
            "plans": [
                {
                    "id": str(p.id),
                    "name": p.name,
                    "tier_level": p.tier_level,
                    "description": p.description,
                    "monthly_price": p.monthly_price,
                    "yearly_price": p.yearly_price,
                    "currency": p.currency,
                    "features": p.features or [],
                    "trial_days": p.trial_days,
                    "is_trial_plan": p.is_trial_plan,
                    "is_featured": p.is_featured,
                    "paystack_plan_code": p.paystack_plan_code,
                }
                for p in plans
            ]
        }
    }


@router.post("/billing/subscribe")
async def subscribe_billing_plan(
    data: BillingSubscribeRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    plan = await session.get(PricingPlan, data.pricing_plan_id)
    if not plan or not plan.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pricing plan not found")

    paystack = PaystackService()
    email = tenant.owner.email or tenant.subdomain or ""

    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tenant owner email not configured")

    # Use plan amount; fallback to plan's monthly price
    amount_kobo = int(plan.monthly_price * 100) if plan.monthly_price else 10000  # ₦10k default

    init_resp = await paystack.initialize_transaction(
        email=email,
        amount_kobo=amount_kobo,
        reference=f"apt-{current_user.id}-{str(plan.id)[:8]}",
        callback_url=f"{settings.frontend_url}/billing/callback",
        plan=plan.paystack_plan_code,
    )

    return {
        "data": {
            "authorization_url": init_resp["authorization_url"],
            "reference": init_resp["reference"],
            "plan_code": init_resp.get("plan", plan.paystack_plan_code),
        }
    }


@router.post("/billing/cancel")
async def cancel_subscription(
    data: BillingCancelRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    sub = await session.get(Subscription, tenant.subscription_id) if hasattr(tenant, "subscription_id") else None
    # Fallback: query subscription by tenant_id
    if sub is None:
        sub = (await session.execute(select(Subscription).where(Subscription.tenant_id == tenant.id))).scalar_one_or_none()

    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active subscription found")

    paystack = PaystackService()

    # Call Paystack subscription disable
    try:
        disable_resp = await paystack.disable_subscription(
            code=sub.paystack_subscription_id or "",
            token=sub.email_token,
        )
    except ValueError:
        disable_resp = {"status": False, "message": "Paystack subscription not found on gateway"}

    # Update local subscription status
    sub.status = "cancelled"
    sub.subscription_status = "non_renewing" if not data.immediate else "cancelled"
    sub.canceled_at = datetime.now(timezone.utc) if data.immediate else None

    if not data.immediate:
        # Keep access until current_period_end
        sub.subscription_status = "non_renewing"

    await session.flush()

    return {
        "data": {
            "status": sub.status,
            "access_until": sub.current_period_end.isoformat() if sub.current_period_end else None,
            "message": "Subscription cancelled. Access continues until period end." if not data.immediate else "Subscription cancelled immediately.",
        }
    }


@router.post("/billing/change-cycle")
async def change_billing_cycle(
    data: BillingChangeCycleRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    sub = (await session.execute(select(Subscription).where(Subscription.tenant_id == tenant.id))).scalar_one_or_none()

    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No subscription found")

    paystack = PaystackService()

    # Update local billing cycle
    sub.billing_cycle = data.billing_cycle

    # If changing plan too, treat as upgrade/downgrade
    if data.pricing_plan_id:
        new_plan = await session.get(PricingPlan, data.pricing_plan_id)
        if not new_plan or not new_plan.is_active:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="New pricing plan not found")
        # Cancel old, create new subscription
        if sub.paystack_subscription_id:
            try:
                await paystack.disable_subscription(
                    code=sub.paystack_subscription_id or "",
                    token=sub.email_token,
                )
            except Exception:
                pass

        # Initialize new subscription with new plan
        email = tenant.owner.email or tenant.subdomain or ""
        amount_kobo = int(new_plan.yearly_price * 100) if data.billing_cycle == "yearly" and new_plan.yearly_price else int(new_plan.monthly_price * 100)

        init_resp = await paystack.initialize_transaction(
            email=email,
            amount_kobo=amount_kobo,
            reference=f"apt-cyc-{current_user.id}-{str(new_plan.id)[:8]}",
            callback_url=f"{settings.frontend_url}/billing/callback",
            plan=new_plan.paystack_plan_code,
        )

        sub.paystack_subscription_id = init_resp.get("reference", "")
        sub.plan_code = new_plan.paystack_plan_code
        sub.pricing_plan_id = new_plan.id
    else:
        # Same plan, different cycle — update via Paystack
        # For simplicity, treat as new subscription creation
        if sub.paystack_subscription_id:
            try:
                await paystack.disable_subscription(
                    code=sub.paystack_subscription_id or "",
                    token=sub.email_token,
                )
            except Exception:
                pass

        init_resp = await paystack.initialize_transaction(
            email=email,
            amount_kobo=10000,
            reference=f"apt-cyc2-{current_user.id}-{str(sub.pricing_plan_id or '')[:8]}",
            callback_url=f"{settings.frontend_url}/billing/callback",
            plan=sub.pricing_plan.paystack_plan_code if sub.pricing_plan else None,
        )

        sub.paystack_subscription_id = init_resp.get("reference", "")
        # Store plan code in metadata instead of direct attribute
        sub.renewal_reminders_sent = {**(sub.renewal_reminders_sent or {}), "plan_code": init_resp.get("plan", "")}

    await session.flush()

    return {
        "data": {
            "status": "updated",
            "new_cycle": data.billing_cycle,
            "next_billing_date": sub.next_billing_date.isoformat() if sub.next_billing_date else None,
            "prorated_amount": 0,
            "next_invoice_date": sub.next_billing_date.isoformat() if sub.next_billing_date else None,
        }
    }
async def get_billing_subscription(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    payload = (await tenant_settings_payload_async(session, tenant))["data"]
    return {
        "data": {
            "plan_name": payload.get("plan_name"),
            "billing_cycle": payload.get("billing_cycle"),
            "status": payload.get("status"),
            "subscription_status": payload.get("subscription_status"),
            "subscription_tier": payload.get("subscription_tier"),
            "trial_end": payload.get("trial_end"),
            "next_billing_date": payload.get("next_billing_date"),
            "current_period_end": payload.get("current_period_end"),
            "is_trial": payload.get("is_trial"),
        }
    }


@router.get("/settings/commission")
async def get_commission_settings(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return commission_settings_payload(tenant)


@router.put("/settings/commission")
async def put_commission_settings(
    data: CommissionSettingsSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_owner(current_user)
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return await update_commission_settings(session, tenant, data.model_dump())


@router.get("/settings/financial")
async def get_financial_settings(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return financial_settings_payload(tenant)


@router.put("/settings/financial")
async def put_financial_settings(
    data: FinancialConfigSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_owner(current_user)
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return await update_financial_settings(session, tenant, data.model_dump())


@router.get("/settings/operational")
async def get_operational_settings(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return operational_settings_payload(tenant)


@router.put("/settings/operational")
async def put_operational_settings(
    data: OperationalConfigSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_owner(current_user)
    tenant = await TenantService.get_tenant(session, current_user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return await update_operational_settings(session, tenant, data.model_dump())


@router.get("/owner/dashboard/metrics")
async def owner_dashboard_metrics(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    _require_owner(current_user)
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    appt_count = await session.scalar(
        select(func.count(Appointment.id)).where(Appointment.tenant_id == current_user.tenant_id, Appointment.start_time >= month_start)
    )
    revenue = await session.scalar(
        select(func.coalesce(func.sum(Appointment.price), 0)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= month_start,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        )
    )
    customers = await session.scalar(select(func.count(Customer.id)).where(Customer.tenant_id == current_user.tenant_id))

    rev_value = float(revenue) if isinstance(revenue, Decimal) else float(revenue or 0)
    return {
        "data": {
            "appointments": {"thisMonth": int(appt_count or 0)},
            "revenue": {"current": rev_value},
            "customers": {"total": int(customers or 0)},
        }
    }


@router.get("/owner/dashboard/pending-actions")
async def owner_dashboard_pending_actions(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    _require_owner(current_user)
    now = datetime.now(timezone.utc)
    pending = await session.scalar(
        select(func.count(Appointment.id)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.status.in_(["scheduled", "pending"]),
            Appointment.start_time >= now - timedelta(days=1),
        )
    )
    return {"data": {"total": int(pending or 0)}}
