"""Tenant settings and dashboard endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import String, func, select, cast
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.lib.deps import db_session, get_current_user
from app.models.appointment import Appointment
from app.models.attendance import AttendanceRecord
from app.models.customer import Customer
from app.models.inventory import InventoryItem
from app.models.payment import Payment
from app.models.service import Service
from app.models.staff import Staff
from app.models.subscription import Subscription
from app.models.time_off_request import TimeOffRequest
from app.models.user import User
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


def _require_dashboard_access(user: User) -> None:
    if user.role not in {"owner", "admin", "manager"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")


class DashboardActionResolutionRequest(BaseModel):
    action_type: str = Field(pattern="^(payment|staff)$")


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
    _require_dashboard_access(current_user)
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    week_start = today_start - timedelta(days=today_start.weekday())
    week_end = week_start + timedelta(days=7)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_end = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
    last_month_start = (month_start - timedelta(days=1)).replace(day=1)
    appointment_statuses = ["scheduled", "confirmed", "in_progress", "completed"]

    appt_count = await session.scalar(
        select(func.count(Appointment.id)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= month_start,
            Appointment.start_time < month_end,
            Appointment.status.in_(appointment_statuses),
        )
    )
    today_count = await session.scalar(
        select(func.count(Appointment.id)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= today_start,
            Appointment.start_time < today_end,
            Appointment.status.in_(appointment_statuses),
        )
    )
    week_count = await session.scalar(
        select(func.count(Appointment.id)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= week_start,
            Appointment.start_time < week_end,
            Appointment.status.in_(appointment_statuses),
        )
    )
    previous_month_count = await session.scalar(
        select(func.count(Appointment.id)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= last_month_start,
            Appointment.start_time < month_start,
            Appointment.status.in_(appointment_statuses),
        )
    )
    current_revenue = await session.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.tenant_id == current_user.tenant_id,
            Payment.created_at >= month_start,
            Payment.created_at < month_end,
            Payment.status == "success",
        )
    )
    previous_revenue = await session.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.tenant_id == current_user.tenant_id,
            Payment.created_at >= last_month_start,
            Payment.created_at < month_start,
            Payment.status == "success",
        )
    )
    rating_result = await session.execute(
        select(func.avg(Staff.rating), func.count(Staff.rating)).where(
            Staff.tenant_id == current_user.tenant_id,
            Staff.rating.is_not(None),
        )
    )
    average_rating, rating_count = rating_result.one()

    pending_payment_result = await session.execute(
        select(func.count(Payment.id), func.coalesce(func.sum(Payment.amount), 0), func.min(Payment.created_at)).where(
            Payment.tenant_id == current_user.tenant_id,
            Payment.status == "pending",
        )
    )
    pending_payment_count, pending_payment_amount, oldest_pending_payment = pending_payment_result.one()

    active_staff_count = await session.scalar(
        select(func.count(Staff.id)).where(
            Staff.tenant_id == current_user.tenant_id,
            Staff.status == "active",
        )
    )
    booked_seconds = await session.scalar(
        select(
            func.coalesce(
                func.sum(
                    func.extract("epoch", Appointment.end_time)
                    - func.extract("epoch", Appointment.start_time)
                ),
                0,
            )
        ).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= week_start,
            Appointment.start_time < week_end,
            Appointment.status.in_(appointment_statuses),
        )
    )
    booked_hours = float(booked_seconds or 0) / 3600
    available_hours = int(active_staff_count or 0) * 40
    expiring_before = now + timedelta(days=30)
    low_stock_count = await session.scalar(
        select(func.count(InventoryItem.id)).where(
            InventoryItem.tenant_id == current_user.tenant_id,
            InventoryItem.is_active.is_(True),
            InventoryItem.quantity < InventoryItem.reorder_level,
        )
    )
    expiring_count = await session.scalar(
        select(func.count(InventoryItem.id)).where(
            InventoryItem.tenant_id == current_user.tenant_id,
            InventoryItem.is_active.is_(True),
            InventoryItem.expiry_date >= now,
            InventoryItem.expiry_date < expiring_before,
        )
    )

    rev_value = float(current_revenue or 0)
    last_val = float(previous_revenue or 0)
    trend_pct = ((rev_value - last_val) / last_val * 100) if last_val > 0 else (100 if rev_value > 0 else 0)
    trend = "up" if trend_pct > 0 else "down" if trend_pct < 0 else "neutral"
    appointment_trend = (
        "up" if (appt_count or 0) > (previous_month_count or 0)
        else "down" if (appt_count or 0) < (previous_month_count or 0)
        else "neutral"
    )

    return {
        "data": {
            "revenue": {
                "current": rev_value,
                "previous": last_val,
                "trend": trend,
                "trendPercentage": round(abs(trend_pct), 2),
            },
            "appointments": {
                "today": int(today_count or 0),
                "thisWeek": int(week_count or 0),
                "thisMonth": int(appt_count or 0),
                "trend": appointment_trend,
            },
            "satisfaction": {
                "score": float(average_rating or 0),
                "count": int(rating_count or 0),
                "trend": "neutral",
            },
            "staffUtilization": {
                "percentage": round(booked_hours / available_hours * 100, 2) if available_hours else 0.0,
                "bookedHours": round(booked_hours, 2),
                "availableHours": float(available_hours),
            },
            "pendingPayments": {
                "count": int(pending_payment_count or 0),
                "totalAmount": float(pending_payment_amount or 0),
                "oldestDate": oldest_pending_payment.isoformat() if oldest_pending_payment else None,
            },
            "inventoryStatus": {
                "lowStockCount": int(low_stock_count or 0),
                "expiringCount": int(expiring_count or 0),
            },
        }
    }


@router.get("/owner/dashboard/pending-actions")
async def owner_dashboard_pending_actions(
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_dashboard_access(current_user)
    now = datetime.now(timezone.utc)
    payments_result = await session.execute(
        select(Payment).where(
            Payment.tenant_id == current_user.tenant_id,
            Payment.status == "pending",
        ).order_by(Payment.created_at.asc())
    )
    time_off_result = await session.execute(
        select(TimeOffRequest).where(
            TimeOffRequest.tenant_id == current_user.tenant_id,
            TimeOffRequest.status == "pending",
        ).order_by(TimeOffRequest.start_date.asc())
    )
    actions = [
        {
            "id": str(payment.id),
            "type": "payment",
            "description": f"Payment of {payment.amount} pending for {(now - payment.created_at).days} days",
            "priority": "high" if (now - payment.created_at).days >= 3 else "medium",
            "dueDate": payment.created_at.isoformat(),
            "actionUrl": "/revenue",
        }
        for payment in payments_result.scalars().all()
    ]
    actions.extend(
        {
            "id": str(request.id),
            "type": "staff",
            "description": f"Staff time-off request from {request.start_date.strftime('%B %d')}",
            "priority": "medium",
            "dueDate": request.start_date.isoformat(),
            "actionUrl": "/staff",
        }
        for request in time_off_result.scalars().all()
    )
    actions.sort(key=lambda action: ({"high": 0, "medium": 1, "low": 2}[action["priority"]], action["dueDate"]))
    return {
        "data": {
            "actions": actions[:limit],
            "total": len(actions),
        }
    }


@router.post("/owner/dashboard/pending-actions/{action_id}/complete")
async def owner_dashboard_complete_action(
    action_id: str,
    payload: DashboardActionResolutionRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_dashboard_access(current_user)
    return await _resolve_dashboard_action(action_id, payload.action_type, "complete", current_user, session)


@router.post("/owner/dashboard/pending-actions/{action_id}/dismiss")
async def owner_dashboard_dismiss_action(
    action_id: str,
    payload: DashboardActionResolutionRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_dashboard_access(current_user)
    return await _resolve_dashboard_action(action_id, payload.action_type, "dismiss", current_user, session)


async def _resolve_dashboard_action(
    action_id: str,
    action_type: str,
    resolution: str,
    current_user: User,
    session: AsyncSession,
):
    if action_type == "payment":
        try:
            payment_id = uuid.UUID(action_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="Payment action not found") from exc
        payment = (
            await session.execute(
                select(Payment).where(
                    Payment.id == payment_id,
                    Payment.tenant_id == current_user.tenant_id,
                    Payment.status == "pending",
                )
            )
        ).scalar_one_or_none()
        if payment is None:
            raise HTTPException(status_code=404, detail="Pending payment action not found")
        payment.status = "success" if resolution == "complete" else "failed"
    elif action_type == "staff":
        try:
            request_id = uuid.UUID(action_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="Time-off action not found") from exc
        time_off = (
            await session.execute(
                select(TimeOffRequest).where(
                    TimeOffRequest.id == request_id,
                    TimeOffRequest.tenant_id == current_user.tenant_id,
                    TimeOffRequest.status == "pending",
                )
            )
        ).scalar_one_or_none()
        if time_off is None:
            raise HTTPException(status_code=404, detail="Pending time-off action not found")
        time_off.status = "approved" if resolution == "complete" else "denied"
        time_off.reviewed_at = datetime.now(timezone.utc)
        time_off.reviewed_by = str(current_user.id)
        if resolution == "dismiss":
            time_off.denial_reason = "Dismissed from dashboard"
    else:
        raise HTTPException(status_code=422, detail="Unsupported dashboard action type")
    await session.flush()
    return {"data": {"id": action_id, "type": action_type, "resolution": resolution}}


@router.get("/owner/dashboard/appointments")
async def owner_dashboard_appointments(
    status: str = "upcoming",
    limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_dashboard_access(current_user)
    now = datetime.now(timezone.utc)

    query = select(Appointment).where(Appointment.tenant_id == current_user.tenant_id)
    count_query = select(func.count(Appointment.id)).where(Appointment.tenant_id == current_user.tenant_id)

    if status == "upcoming":
        status_filter = (Appointment.start_time >= now, Appointment.status.in_(["scheduled", "confirmed"]))
        query = query.where(*status_filter)
        count_query = count_query.where(*status_filter)
    elif status == "past":
        query = query.where(Appointment.start_time < now)
        count_query = count_query.where(Appointment.start_time < now)
    elif status == "all":
        pass
    else:
        query = query.where(Appointment.status == status)
        count_query = count_query.where(Appointment.status == status)

    total = int(await session.scalar(count_query) or 0)
    if status == "upcoming":
        query = query.order_by(Appointment.start_time.asc())
    else:
        query = query.order_by(Appointment.start_time.desc())
    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    appointments = result.scalars().all()

    # Build response with customer/service/staff names
    # Staff names come from User model via user_id
    appointment_data = []
    for appt in appointments:
        try:
            customer_id = uuid.UUID(str(appt.customer_id)) if appt.customer_id else None
            service_id = uuid.UUID(str(appt.service_id))
            staff_id = uuid.UUID(str(appt.staff_id))
        except ValueError:
            customer_id = service_id = staff_id = None
        customer = await session.get(Customer, customer_id) if customer_id else None
        service = await session.get(Service, service_id) if service_id else None
        staff = await session.get(Staff, staff_id) if staff_id else None
        try:
            staff_user_id = uuid.UUID(str(staff.user_id)) if staff and staff.user_id else None
        except ValueError:
            staff_user_id = None
        staff_user = await session.get(User, staff_user_id) if staff_user_id else None

        appointment_data.append({
            "id": str(appt.id),
            "customerName": (customer.first_name + " " + customer.last_name) if customer else (appt.guest_name or "Walk-in"),
            "serviceName": service.name if service else "Unknown Service",
            "staffName": (staff_user.first_name + " " + staff_user.last_name) if staff_user else "Unknown Staff",
            "startTime": appt.start_time.isoformat(),
            "endTime": appt.end_time.isoformat(),
            "status": appt.status,
        })

    return {
        "data": {
            "appointments": appointment_data,
            "total": total,
            "limit": limit,
            "offset": offset,
        }
    }


@router.get("/owner/dashboard/revenue-analytics")
async def owner_dashboard_revenue_analytics(
    period: str = Query("daily", pattern="^(daily|weekly|monthly)$"),
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_dashboard_access(current_user)
    now = datetime.now(timezone.utc)
    window_days = min(days, {"daily": 30, "weekly": 90, "monthly": 365}[period])
    start = now - timedelta(days=window_days)

    payments = (
        await session.execute(
            select(Payment).where(
                Payment.tenant_id == current_user.tenant_id,
                Payment.status == "success",
                Payment.created_at >= start,
                Payment.created_at <= now,
            ).order_by(Payment.created_at.asc())
        )
    ).scalars().all()
    service_ids = {payment.service_id for payment in payments if payment.service_id}
    staff_ids = {payment.staff_id for payment in payments if payment.staff_id}
    services = (
        (await session.execute(select(Service).where(Service.id.in_(service_ids)))).scalars().all()
        if service_ids else []
    )
    staff_rows = (
        (await session.execute(select(Staff).where(Staff.id.in_(staff_ids)))).scalars().all()
        if staff_ids else []
    )
    service_names = {service.id: service.name for service in services}
    users_by_id = {}
    for staff in staff_rows:
        try:
            user_id = uuid.UUID(str(staff.user_id))
        except ValueError:
            continue
        user = await session.get(User, user_id)
        if user:
            users_by_id[staff.id] = f"{user.first_name} {user.last_name}".strip()

    daily_totals: dict[str, float] = {}
    weekly_totals: dict[datetime, float] = {}
    monthly_totals: dict[datetime, float] = {}
    service_totals: dict[str, float] = {}
    staff_totals: dict[str, float] = {}
    total_revenue = 0.0
    for payment in payments:
        amount = float(payment.amount)
        total_revenue += amount
        created_at = payment.created_at
        date_key = created_at.date().isoformat()
        week_start = (created_at - timedelta(days=created_at.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        month_start = created_at.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        daily_totals[date_key] = daily_totals.get(date_key, 0) + amount
        weekly_totals[week_start] = weekly_totals.get(week_start, 0) + amount
        monthly_totals[month_start] = monthly_totals.get(month_start, 0) + amount
        if payment.service_id:
            name = service_names.get(payment.service_id, "Unknown Service")
            service_totals[name] = service_totals.get(name, 0) + amount
        if payment.staff_id:
            name = users_by_id.get(payment.staff_id, "Unknown Staff")
            staff_totals[name] = staff_totals.get(name, 0) + amount

    daily_revenue = [
        {"date": key, "label": key, "revenue": round(value, 2)}
        for key, value in sorted(daily_totals.items())
    ]
    weekly_revenue = [
        {"date": key.date().isoformat(), "label": f"Week of {key.strftime('%b %d')}", "revenue": round(value, 2)}
        for key, value in sorted(weekly_totals.items())
    ]
    monthly_revenue = [
        {"date": key.date().isoformat(), "label": key.strftime("%B %Y"), "revenue": round(value, 2)}
        for key, value in sorted(monthly_totals.items())
    ]
    by_service = [
        {"serviceName": name, "revenue": round(value, 2), "percentage": round(value / total_revenue * 100, 2) if total_revenue else 0}
        for name, value in sorted(service_totals.items(), key=lambda item: item[1], reverse=True)
    ]
    by_staff = [
        {"staffName": name, "revenue": round(value, 2), "percentage": round(value / total_revenue * 100, 2) if total_revenue else 0}
        for name, value in sorted(staff_totals.items(), key=lambda item: item[1], reverse=True)[:5]
    ]
    previous_start = start - timedelta(days=window_days)
    previous_revenue = await session.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.tenant_id == current_user.tenant_id,
            Payment.status == "success",
            Payment.created_at >= previous_start,
            Payment.created_at < start,
        )
    )
    previous_value = float(previous_revenue or 0)
    growth_percentage = ((total_revenue - previous_value) / previous_value * 100) if previous_value else 0.0
    average_daily_revenue = total_revenue / max(1, (now.date() - start.date()).days + 1)

    return {
        "data": {
            "dailyRevenue": daily_revenue,
            "weeklyRevenue": weekly_revenue,
            "monthlyRevenue": monthly_revenue,
            "byService": by_service,
            "byStaff": by_staff,
            "totalRevenue": round(total_revenue, 2),
            "averageDailyRevenue": round(average_daily_revenue, 2),
            "growthPercentage": round(growth_percentage, 2),
            "period": period,
            "days": window_days,
        }
    }


@router.get("/owner/dashboard/revenue")
async def owner_dashboard_revenue(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    _require_owner(current_user)
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month_start = (month_start - timedelta(days=1)).replace(day=1)

    # Current month revenue
    current_revenue = await session.scalar(
        select(func.coalesce(func.sum(Appointment.price), 0)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= month_start,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        )
    )
    # Last month revenue
    last_revenue = await session.scalar(
        select(func.coalesce(func.sum(Appointment.price), 0)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= last_month_start,
            Appointment.start_time < month_start,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        )
    )

    current_val = float(current_revenue) if isinstance(current_revenue, Decimal) else float(current_revenue or 0)
    last_val = float(last_revenue) if isinstance(last_revenue, Decimal) else float(last_revenue or 0)

    growth = ((current_val - last_val) / last_val * 100) if last_val > 0 else 0

    # Daily revenue for current month
    daily_result = await session.execute(
        select(
            func.date(Appointment.start_time).label("date"),
            func.coalesce(func.sum(Appointment.price), 0).label("revenue"),
        ).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= month_start,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        ).group_by(func.date(Appointment.start_time)).order_by(func.date(Appointment.start_time))
    )
    daily_revenue = [{"date": str(row.date), "revenue": float(row.revenue) if isinstance(row.revenue, Decimal) else float(row.revenue or 0)} for row in daily_result.all()]

    # Weekly revenue
    weekly_result = await session.execute(
        select(
            func.date_trunc("week", Appointment.start_time).label("week_start"),
            func.coalesce(func.sum(Appointment.price), 0).label("revenue"),
        ).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= month_start,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        ).group_by("week_start").order_by("week_start")
    )
    weekly_revenue = [{"date": str(row.week_start), "revenue": float(row.revenue) if isinstance(row.revenue, Decimal) else float(row.revenue or 0)} for row in weekly_result.all()]

    # Monthly revenue (last 6 months)
    six_months_ago = month_start - timedelta(days=180)
    monthly_result = await session.execute(
        select(
            func.date_trunc("month", Appointment.start_time).label("month_start"),
            func.coalesce(func.sum(Appointment.price), 0).label("revenue"),
        ).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= six_months_ago,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        ).group_by("month_start").order_by("month_start")
    )
    monthly_revenue = [{"date": str(row.month_start), "revenue": float(row.revenue) if isinstance(row.revenue, Decimal) else float(row.revenue or 0)} for row in monthly_result.all()]

    # By service
    service_result = await session.execute(
        select(
            Service.name,
            func.coalesce(func.sum(Appointment.price), 0).label("revenue"),
        ).join(Service, Service.id == cast(Appointment.service_id, PG_UUID)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= month_start,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        ).group_by(Service.name).order_by(func.sum(Appointment.price).desc())
    )
    total_svc_rev = sum(float(row.revenue) if isinstance(row.revenue, Decimal) else float(row.revenue or 0) for row in service_result.all())
    service_result2 = await session.execute(
        select(
            Service.name,
            func.coalesce(func.sum(Appointment.price), 0).label("revenue"),
        ).join(Service, Service.id == cast(Appointment.service_id, PG_UUID)).where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= month_start,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        ).group_by(Service.name).order_by(func.sum(Appointment.price).desc())
    )
    by_service = [
        {
            "serviceName": row.name,
            "revenue": float(row.revenue) if isinstance(row.revenue, Decimal) else float(row.revenue or 0),
            "percentage": ((float(row.revenue) if isinstance(row.revenue, Decimal) else float(row.revenue or 0)) / total_svc_rev * 100) if total_svc_rev > 0 else 0,
        }
        for row in service_result2.all()
    ]

    # By staff
    from app.models.user import User as UserModel
    staff_result = await session.execute(
        select(
            UserModel.first_name,
            UserModel.last_name,
            func.coalesce(func.sum(Appointment.price), 0).label("revenue"),
        ).join(Staff, Staff.id == cast(Appointment.staff_id, PG_UUID))
        .join(UserModel, UserModel.id == cast(Staff.user_id, PG_UUID))
        .where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= month_start,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        ).group_by(UserModel.id, UserModel.first_name, UserModel.last_name).order_by(func.sum(Appointment.price).desc())
    )
    total_staff_rev = sum(float(row.revenue) if isinstance(row.revenue, Decimal) else float(row.revenue or 0) for row in staff_result.all())
    staff_result2 = await session.execute(
        select(
            UserModel.first_name,
            UserModel.last_name,
            func.coalesce(func.sum(Appointment.price), 0).label("revenue"),
        ).join(Staff, Staff.id == cast(Appointment.staff_id, PG_UUID))
        .join(UserModel, UserModel.id == cast(Staff.user_id, PG_UUID))
        .where(
            Appointment.tenant_id == current_user.tenant_id,
            Appointment.start_time >= month_start,
            Appointment.status.in_(["completed", "confirmed", "scheduled"]),
        ).group_by(UserModel.id, UserModel.first_name, UserModel.last_name).order_by(func.sum(Appointment.price).desc())
    )
    by_staff = [
        {
            "staffName": f"{row.first_name} {row.last_name}",
            "revenue": float(row.revenue) if isinstance(row.revenue, Decimal) else float(row.revenue or 0),
            "percentage": ((float(row.revenue) if isinstance(row.revenue, Decimal) else float(row.revenue or 0)) / total_staff_rev * 100) if total_staff_rev > 0 else 0,
        }
        for row in staff_result2.all()
    ]

    avg_daily = current_val / max(1, now.day)

    return {
        "data": {
            "totalRevenue": current_val,
            "averageDailyRevenue": avg_daily,
            "growthPercentage": growth,
            "dailyRevenue": daily_revenue,
            "weeklyRevenue": weekly_revenue,
            "monthlyRevenue": monthly_revenue,
            "byService": by_service,
            "byStaff": by_staff,
        }
    }


@router.get("/owner/dashboard/staff")
@router.get("/owner/dashboard/staff-performance")
async def owner_dashboard_staff(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    _require_dashboard_access(current_user)
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    previous_month_start = (month_start - timedelta(days=1)).replace(day=1)
    week_start = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=now.weekday())
    week_end = week_start + timedelta(days=7)

    staff_rows = (
        await session.execute(
            select(Staff, User)
            .outerjoin(User, cast(User.id, String) == Staff.user_id)
            .where(Staff.tenant_id == current_user.tenant_id, Staff.status == "active")
        )
    ).all()
    staff_ids = [staff.id for staff, _ in staff_rows]
    if not staff_ids:
        return {
            "data": {
                "topStaff": [],
                "averageUtilization": 0.0,
                "averageSatisfaction": None,
                "averageAttendance": 0.0,
            }
        }

    current_payments = (
        await session.execute(
            select(Payment.staff_id, func.sum(Payment.amount))
            .where(
                Payment.tenant_id == current_user.tenant_id,
                Payment.staff_id.in_(staff_ids),
                Payment.status == "success",
                Payment.created_at >= month_start,
                Payment.created_at < (month_start.replace(day=28) + timedelta(days=4)).replace(day=1),
            )
            .group_by(Payment.staff_id)
        )
    ).all()
    previous_payments = (
        await session.execute(
            select(Payment.staff_id, func.sum(Payment.amount))
            .where(
                Payment.tenant_id == current_user.tenant_id,
                Payment.staff_id.in_(staff_ids),
                Payment.status == "success",
                Payment.created_at >= previous_month_start,
                Payment.created_at < month_start,
            )
            .group_by(Payment.staff_id)
        )
    ).all()
    utilization_rows = (
        await session.execute(
            select(
                cast(Appointment.staff_id, PG_UUID),
                func.coalesce(
                    func.sum(
                        func.extract("epoch", Appointment.end_time)
                        - func.extract("epoch", Appointment.start_time)
                    ),
                    0,
                ),
            )
            .where(
                Appointment.tenant_id == current_user.tenant_id,
                cast(Appointment.staff_id, PG_UUID).in_(staff_ids),
                Appointment.start_time >= week_start,
                Appointment.start_time < week_end,
                Appointment.status.in_(["scheduled", "confirmed", "in_progress", "completed"]),
            )
            .group_by(cast(Appointment.staff_id, PG_UUID))
        )
    ).all()
    attendance_rows = (
        await session.execute(
            select(cast(AttendanceRecord.staff_id, PG_UUID), func.count(func.distinct(func.date(AttendanceRecord.date))))
            .where(
                AttendanceRecord.tenant_id == current_user.tenant_id,
                cast(AttendanceRecord.staff_id, PG_UUID).in_(staff_ids),
                AttendanceRecord.date >= month_start,
                AttendanceRecord.date < now,
            )
            .group_by(cast(AttendanceRecord.staff_id, PG_UUID))
        )
    ).all()

    current_revenue_by_staff = {staff_id: float(value or 0) for staff_id, value in current_payments}
    previous_revenue_by_staff = {staff_id: float(value or 0) for staff_id, value in previous_payments}
    booked_seconds_by_staff = {staff_id: float(value or 0) for staff_id, value in utilization_rows}
    attendance_days_by_staff = {staff_id: int(value or 0) for staff_id, value in attendance_rows}
    weekdays_elapsed = sum(
        1 for day_offset in range((now.date() - month_start.date()).days + 1)
        if (month_start.date() + timedelta(days=day_offset)).weekday() < 5
    )

    top_staff = []
    for staff, staff_user in staff_rows:
        current_revenue = current_revenue_by_staff.get(staff.id, 0.0)
        previous_revenue = previous_revenue_by_staff.get(staff.id, 0.0)
        booked_hours = booked_seconds_by_staff.get(staff.id, 0.0) / 3600
        utilization = min(100.0, booked_hours / 40 * 100)
        attendance = attendance_days_by_staff.get(staff.id, 0) / weekdays_elapsed * 100 if weekdays_elapsed else 0.0
        top_staff.append(
            {
                "staffId": str(staff.id),
                "staffName": f"{staff_user.first_name} {staff_user.last_name}".strip() if staff_user else "Unknown Staff",
                "revenueRank": 0,
                "revenue": round(current_revenue, 2),
                "previousPeriodRevenue": round(previous_revenue, 2),
                "revenueGrowth": round((current_revenue - previous_revenue) / previous_revenue * 100, 2) if previous_revenue else 0.0,
                "utilizationRate": round(utilization, 2),
                "satisfactionScore": float(staff.rating) if staff.rating is not None else None,
                "attendanceRate": round(attendance, 2),
            }
        )

    top_staff.sort(key=lambda item: item["revenue"], reverse=True)
    for rank, staff_data in enumerate(top_staff, start=1):
        staff_data["revenueRank"] = rank
    top_five = top_staff[:5]
    average_utilization = sum(item["utilizationRate"] for item in top_staff) / len(top_staff)
    rated = [float(staff.rating) for staff, _ in staff_rows if staff.rating is not None]
    average_satisfaction = sum(rated) / len(rated) if rated else None
    average_attendance = sum(item["attendanceRate"] for item in top_staff) / len(top_staff)

    return {
        "data": {
            "topStaff": top_five,
            "averageUtilization": round(average_utilization, 2),
            "averageSatisfaction": round(average_satisfaction, 2) if average_satisfaction is not None else None,
            "averageAttendance": round(average_attendance, 2),
        }
    }
