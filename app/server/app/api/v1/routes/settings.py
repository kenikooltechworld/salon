"""Tenant settings and dashboard endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, literal, cast
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.lib.deps import db_session, get_current_user
from app.models.appointment import Appointment
from app.models.appointment_history import AppointmentHistory
from app.models.customer import Customer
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
        select(func.avg(AppointmentHistory.rating), func.count(AppointmentHistory.rating)).where(
            AppointmentHistory.tenant_id == current_user.tenant_id,
            AppointmentHistory.rating.is_not(None),
        )
    )
    average_rating, rating_count = rating_result.one()

    pending_payment_result = await session.execute(
        select(func.count(Payment.id), func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.tenant_id == current_user.tenant_id,
            Payment.status == "pending",
        )
    )
    pending_payment_count, pending_payment_amount = pending_payment_result.one()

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
            },
            "inventoryStatus": {
                "lowStockCount": None,
                "expiringCount": None,
            },
        }
    }


@router.get("/owner/dashboard/pending-actions")
async def owner_dashboard_pending_actions(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    _require_owner(current_user)
    now = datetime.now(timezone.utc)
    payments_result = await session.execute(
        select(Payment).where(
            Payment.tenant_id == current_user.tenant_id,
            Payment.status == "pending",
        ).order_by(Payment.created_at.asc()).limit(10)
    )
    time_off_result = await session.execute(
        select(TimeOffRequest).where(
            TimeOffRequest.tenant_id == current_user.tenant_id,
            TimeOffRequest.status == "pending",
        ).order_by(TimeOffRequest.requested_at.asc()).limit(10)
    )
    payment_count = await session.scalar(
        select(func.count(Payment.id)).where(
            Payment.tenant_id == current_user.tenant_id,
            Payment.status == "pending",
        )
    )
    time_off_count = await session.scalar(
        select(func.count(TimeOffRequest.id)).where(
            TimeOffRequest.tenant_id == current_user.tenant_id,
            TimeOffRequest.status == "pending",
        )
    )

    actions = [
        {
            "id": str(payment.id),
            "type": "payment",
            "description": f"Payment of {payment.amount} is pending",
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
            "description": "Time-off request awaiting review",
            "priority": "medium",
            "dueDate": request.requested_at.isoformat(),
            "actionUrl": "/staff",
        }
        for request in time_off_result.scalars().all()
    )
    actions.sort(key=lambda action: ({"high": 0, "medium": 1, "low": 2}[action["priority"]], action["dueDate"]))
    return {
        "data": {
            "actions": actions[:10],
            "total": int(payment_count or 0) + int(time_off_count or 0),
        }
    }


@router.get("/owner/dashboard/appointments")
async def owner_dashboard_appointments(
    status: str = "upcoming",
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    _require_owner(current_user)
    now = datetime.now(timezone.utc)

    query = select(Appointment).where(Appointment.tenant_id == current_user.tenant_id)

    if status == "upcoming":
        query = query.where(Appointment.start_time >= now, Appointment.status.in_(["scheduled", "confirmed"]))
    elif status == "past":
        query = query.where(Appointment.start_time < now)
    elif status == "all":
        pass
    else:
        query = query.where(Appointment.status == status)

    query = query.order_by(Appointment.start_time.asc()).limit(50)

    result = await session.execute(query)
    appointments = result.scalars().all()

    # Build response with customer/service/staff names
    # Staff names come from User model via user_id
    appointment_data = []
    for appt in appointments:
        customer = await session.get(Customer, appt.customer_id) if appt.customer_id else None
        service = await session.get(Service, appt.service_id)
        staff = await session.get(Staff, appt.staff_id)
        staff_user = await session.get(User, staff.user_id) if staff else None

        appointment_data.append({
            "id": str(appt.id),
            "customerName": (customer.first_name + " " + customer.last_name) if customer else (appt.guest_name or "Walk-in"),
            "serviceName": service.name if service else "Unknown Service",
            "staffName": (staff_user.first_name + " " + staff_user.last_name) if staff_user else "Unknown Staff",
            "startTime": appt.start_time.isoformat(),
            "endTime": appt.end_time.isoformat(),
            "status": appt.status,
        })

    return {"data": appointment_data}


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
        ).group_by(func.date_trunc("week", Appointment.start_time)).order_by(func.date_trunc("week", Appointment.start_time))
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
        ).group_by(func.date_trunc("month", Appointment.start_time)).order_by(func.date_trunc("month", Appointment.start_time))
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
async def owner_dashboard_staff(current_user: User = Depends(get_current_user), session: AsyncSession = Depends(db_session)):
    _require_owner(current_user)
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # Get all staff for this tenant (join User for names)
    staff_result = await session.execute(
        select(Staff, User).outerjoin(User, User.id == cast(Staff.user_id, PG_UUID)).where(Staff.tenant_id == current_user.tenant_id, Staff.status == "active")
    )
    staff_rows = staff_result.all()

    top_staff = []
    total_utilization = 0
    total_satisfaction = 0
    satisfaction_count = 0
    total_attendance = 0

    for staff, staff_user in staff_rows:
        # Revenue for this staff this month
        staff_revenue = await session.scalar(
            select(func.coalesce(func.sum(Appointment.price), 0)).where(
                Appointment.tenant_id == current_user.tenant_id,
                cast(Appointment.staff_id, PG_UUID) == staff.id,
                Appointment.start_time >= month_start,
                Appointment.status.in_(["completed", "confirmed", "scheduled"]),
            )
        )
        staff_rev = float(staff_revenue) if isinstance(staff_revenue, Decimal) else float(staff_revenue or 0)

        # Appointments count for utilization
        appt_count = await session.scalar(
            select(func.count(Appointment.id)).where(
                Appointment.tenant_id == current_user.tenant_id,
                cast(Appointment.staff_id, PG_UUID) == staff.id,
                Appointment.start_time >= month_start,
            )
        )

        # Utilization = appointments / available capacity (rough estimate: 200 hours/month = 400 appts of 30 min)
        utilization = min(100.0, (int(appt_count or 0) / 400.0) * 100.0)

        # Rating as satisfaction
        satisfaction = float(staff.rating) if staff.rating else None
        if satisfaction is not None:
            total_satisfaction += satisfaction
            satisfaction_count += 1

        # Attendance placeholder
        attendance = 95.0

        total_utilization += utilization
        total_attendance += attendance

        staff_name = f"{staff_user.first_name} {staff_user.last_name}" if staff_user else "Unknown Staff"

        top_staff.append({
            "staffId": str(staff.id),
            "staffName": staff_name,
            "revenueRank": 0,
            "revenue": staff_rev,
            "revenueGrowth": 0,
            "utilizationRate": round(utilization, 2),
            "satisfactionScore": satisfaction,
            "attendanceRate": attendance,
        })

    # Sort by revenue and assign rank
    top_staff.sort(key=lambda x: x["revenue"], reverse=True)
    for i, s in enumerate(top_staff):
        s["revenueRank"] = i + 1

    staff_count = len(staff_rows)
    avg_utilization = total_utilization / staff_count if staff_count > 0 else 0.0
    avg_satisfaction = total_satisfaction / satisfaction_count if satisfaction_count > 0 else None
    avg_attendance = total_attendance / staff_count if staff_count > 0 else 0.0

    return {
        "data": {
            "topStaff": top_staff,
            "averageUtilization": round(avg_utilization, 2),
            "averageSatisfaction": avg_satisfaction,
            "averageAttendance": round(avg_attendance, 2),
        }
    }
