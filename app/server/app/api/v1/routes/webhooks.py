"""Paystack webhook routes."""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select

from app.db import get_session_factory
from app.models.appointment import Appointment
from app.models.invoice import Invoice
from app.models.payment import Payment as PaymentModel
from app.services.invoice_service import InvoiceService
from app.services.payment_service import create_appointment_from_payment_metadata

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks", tags=["webhooks"])


# ── Helpers ─────────────────────────────────────────────────────

def _get_paystack_service() -> Any:
    from app.services.paystack_service import PaystackService

    return PaystackService


# ── Paystack webhook receiver ────────────────────────────────────

@router.post("/paystack")
async def handle_paystack_webhook(request: Request):
    """Handle Paystack webhook events.

    Verifies signature, processes charge.success / charge.failed /
    charge.cancelled, bank.transfer.rejected, updates payment, invoice
    and appointment status.
    """
    body_bytes = await request.body()
    body_str = body_bytes.decode("utf-8")

    signature = request.headers.get("X-Paystack-Signature")
    if not signature:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-Paystack-Signature header",
        )

    pss = _get_paystack_service()()
    if not pss.verify_webhook_signature(body_str, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )

    try:
        webhook_data = json.loads(body_str)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc}")

    event = webhook_data.get("event") or ""
    data = webhook_data.get("data") or {}
    reference = data.get("reference") or ""
    logger.info(f"Valid webhook received: event={event}, reference={reference}")

    if not reference:
        logger.warning("Webhook received without reference in data")
        return {"success": True, "message": "No reference, ignored"}

    session_factory = get_session_factory()
    if session_factory is None:
        raise HTTPException(status_code=500, detail="Database not configured")

    async with session_factory() as session:
        result = await session.execute(
            select(PaymentModel).where(PaymentModel.reference == reference)
        )
        payment: PaymentModel | None = result.scalar_one_or_none()

        if payment is None:
            logger.warning(f"Payment not found for reference: {reference}")
            return {"success": True, "message": "Payment not found"}

        extracted = pss.extract_webhook_data(webhook_data)

        if event == "charge.success":
            await _handle_charge_success(payment, extracted, session)
        elif event == "bank.transfer.rejected":
            await _handle_transfer_rejected(payment, extracted, session)
        elif event == "charge.failed":
            await _handle_charge_failed(payment, extracted, session)
        elif event in ("charge.cancelled", "charge.abandoned"):
            await _handle_charge_cancelled(payment, extracted, session)
        elif event == "refund.success":
            await _handle_refund_success(extracted, session)
        elif event == "subscription.create":
            await _handle_subscription_create(extracted, session)
        elif event == "invoice.create":
            await _handle_invoice_create(extracted, session)
        elif event == "invoice.payment_failed":
            await _handle_invoice_payment_failed(extracted, session)
        elif event == "invoice.update":
            await _handle_invoice_update(extracted, session)
        elif event == "subscription.not_renew":
            await _handle_subscription_not_renew(extracted, session)
        elif event == "subscription.disable":
            await _handle_subscription_disable(extracted, session)
        else:
            logger.info(f"Unhandled webhook event: {event}")

    return {"success": True, "message": "Webhook processed successfully"}


# ── Event handlers ───────────────────────────────────────────────

async def _handle_charge_success(
    payment: PaymentModel,
    extracted: dict[str, Any],
    session,
) -> None:
    """Handle charge.success — mark payment, invoice and appointment."""
    logger.info(f"Processing charge.success for payment {payment.id}")

    payment.status = "success"
    payment.metadata_ = {
        **(payment.metadata_ or {}),
        "paystack_transaction_id": extracted.get("transaction_id"),
        "paystack_authorization": extracted.get("authorization"),
        "webhook_processed_at": str(extracted.get("paid_at")),
    }
    await session.flush()

    # Deferred booking: create the appointment only now that payment succeeded.
    try:
        await create_appointment_from_payment_metadata(payment.tenant_id, payment, session)
    except Exception as exc:  # pragma: no cover
        logger.error(f"Failed to create appointment for payment {payment.id}: {exc}")

    # Mark invoice paid if linked
    if payment.invoice_id:
        invoice = (
            await session.execute(select(Invoice).where(Invoice.id == payment.invoice_id))
        ).scalar_one_or_none()
        if invoice:
            try:
                await InvoiceService(session).mark_paid(
                    payment.tenant_id, invoice.id
                )
                logger.info(f"Invoice {invoice.id} marked as paid")
            except Exception as exc:  # pragma: no cover
                logger.error(f"Failed to mark invoice {invoice.id} paid: {exc}")

    # Mark appointment paid if booking metadata carries appointment id
    metadata = payment.metadata_ or {}
    booking_meta = metadata.get("booking_meta") or {}
    appointment_id = booking_meta.get("appointment_id") or metadata.get("appointment_id")
    if appointment_id:
        try:
            appt_id = uuid.UUID(str(appointment_id))
        except (ValueError, TypeError):
            appt_id = None
        if appt_id is not None:
            appt = (
                await session.execute(
                    select(Appointment).where(Appointment.id == appt_id)
                )
            ).scalar_one_or_none()
            if appt:
                appt.payment_status = "paid"
                appt.payment_id = str(payment.id)
                logger.info(f"Appointment {appt.id} marked as paid")

    await session.commit()


async def _handle_transfer_rejected(
    payment: PaymentModel,
    extracted: dict[str, Any],
    session,
) -> None:
    """Handle bank.transfer.rejected — wrong amount or fraud-rejected transfer."""
    logger.info(f"Processing bank.transfer.rejected for payment {payment.id}")
    payment.status = "failed"
    payment.metadata_ = {
        **(payment.metadata_ or {}),
        "failure_reason": extracted.get("gateway_response") or "Transfer rejected (wrong amount or fraud check)",
        "paystack_transaction_id": extracted.get("transaction_id"),
        "webhook_processed_at": str(extracted.get("paid_at")),
    }
    await session.commit()


async def _handle_charge_failed(
    payment: PaymentModel,
    extracted: dict[str, Any],
    session,
) -> None:
    """Handle charge.failed — mark payment as failed."""
    logger.info(f"Processing charge.failed for payment {payment.id}")

    payment.status = "failed"
    payment.metadata_ = {
        **(payment.metadata_ or {}),
        "failure_reason": extracted.get("failure_reason")
        or extracted.get("gateway_response"),
        "paystack_transaction_id": extracted.get("transaction_id"),
        "webhook_processed_at": str(extracted.get("paid_at")),
    }
    await session.commit()


async def _handle_charge_cancelled(
    payment: PaymentModel,
    extracted: dict[str, Any],
    session,
) -> None:
    """Handle charge.cancelled / charge.abandoned."""
    logger.info(f"Processing charge.cancelled for payment {payment.id}")

    payment.status = "cancelled"
    payment.metadata_ = {
        **(payment.metadata_ or {}),
        "cancel_reason": extracted.get("gateway_response")
        or "Payment cancelled by user",
        "paystack_transaction_id": extracted.get("transaction_id"),
        "webhook_processed_at": str(extracted.get("paid_at")),
    }
    await session.commit()


async def _handle_refund_success(
    extracted: dict[str, Any],
    session,
) -> None:
    """Handle refund.success — record refund metadata on payment."""
    reference = extracted.get("reference")
    if not reference:
        logger.warning("Refund webhook received without reference")
        return

    payment = (
        await session.execute(
            select(PaymentModel).where(PaymentModel.reference == reference)
        )
    ).scalar_one_or_none()
    if not payment:
        logger.warning(f"Payment not found for refund reference: {reference}")
        return

    payment.metadata_ = {
        **(payment.metadata_ or {}),
        "refund_id": reference,
        "refund_status": "success",
        "webhook_processed_at": str(extracted.get("paid_at")),
    }
    await session.commit()
    logger.info(f"Payment {payment.id} updated with refund information")


# ── Subscription event handlers ──────────────────────────────────────────

async def _handle_subscription_create(extracted: dict[str, Any], session) -> None:
    """Handle subscription.create — create/update local subscription record."""
    logger.info("Processing subscription.create webhook")
    data = extracted
    subscription_code = data.get("subscription_code") or data.get("data", {}).get("subscription_code")
    customer_email = data.get("customer_email") or data.get("data", {}).get("customer", {}).get("email")
    plan_code = data.get("plan_code") or data.get("data", {}).get("plan", {}).get("plan_code")
    next_payment_date = data.get("next_payment_date") or data.get("data", {}).get("next_payment_date")
    email_token = data.get("email_token") or data.get("data", {}).get("email_token")

    if not subscription_code or not customer_email:
        logger.warning("subscription.create missing required fields")
        return

    from app.models.subscription import Subscription
    from app.models.tenant import Tenant
    from app.models.pricing_plan import PricingPlan
    from sqlalchemy import select
    from datetime import datetime

    # Find tenant by owner email or subdomain
    tenant = (
        await session.execute(select(Tenant).where(Tenant.email == customer_email))
    ).scalar_one_or_none()
    if not tenant:
        logger.warning(f"No tenant found for subscription email: {customer_email}")
        return

    # Find pricing plan by paystack_plan_code
    plan = (
        await session.execute(select(PricingPlan).where(PricingPlan.paystack_plan_code == plan_code))
    ).scalar_one_or_none()
    if not plan:
        logger.warning(f"No pricing plan found for paystack plan_code: {plan_code}")
        return

    # Check if subscription already exists
    existing_sub = (
        await session.execute(select(Subscription).where(Subscription.paystack_subscription_id == subscription_code))
    ).scalar_one_or_none()

    if existing_sub:
        logger.info(f"Subscription {subscription_code} already exists, updating")
        existing_sub.status = "active"
        existing_sub.subscription_status = "active"
        existing_sub.paystack_plan_id = plan_code
        existing_sub.email_token = email_token
        existing_sub.next_billing_date = datetime.fromisoformat(next_payment_date.replace("Z", "+00:00")) if next_payment_date else None
        existing_sub.current_period_end = datetime.fromisoformat(next_payment_date.replace("Z", "+00:00")) if next_payment_date else None
        await session.commit()
        return

    # Create new subscription
    sub = Subscription(
        tenant_id=tenant.id,
        pricing_plan_id=plan.id,
        billing_cycle="monthly" if plan.monthly_price else "yearly",
        current_period_start=datetime.now(timezone.utc),
        current_period_end=datetime.fromisoformat(next_payment_date.replace("Z", "+00:00")) if next_payment_date else datetime.now(timezone.utc),
        next_billing_date=datetime.fromisoformat(next_payment_date.replace("Z", "+00:00")) if next_payment_date else datetime.now(timezone.utc),
        status="active",
        subscription_status="active",
        paystack_subscription_id=subscription_code,
        paystack_plan_id=plan_code,
        email_token=email_token,
        is_trial=False,
    )
    session.add(sub)
    await session.commit()
    logger.info(f"Created subscription {sub.id} for tenant {tenant.id}")


async def _handle_invoice_create(extracted: dict[str, Any], session) -> None:
    """Handle invoice.create — log upcoming charge."""
    logger.info("Processing invoice.create webhook")
    # Could send "upcoming payment" notification to tenant
    pass


async def _handle_invoice_payment_failed(extracted: dict[str, Any], session) -> None:
    """Handle invoice.payment_failed — mark subscription as past_due, start dunning."""
    logger.info("Processing invoice.payment_failed webhook")
    data = extracted.get("data") or extracted
    subscription_code = data.get("subscription", {}).get("subscription_code")

    if not subscription_code:
        logger.warning("invoice.payment_failed missing subscription_code")
        return

    from app.models.subscription import Subscription
    from sqlalchemy import select

    sub = (
        await session.execute(select(Subscription).where(Subscription.paystack_subscription_id == subscription_code))
    ).scalar_one_or_none()

    if not sub:
        logger.warning(f"Subscription not found for code: {subscription_code}")
        return

    sub.status = "past_due"
    sub.subscription_status = "attention"
    sub.failed_payment_count = (sub.failed_payment_count or 0) + 1
    await session.commit()
    logger.info(f"Subscription {sub.id} marked as past_due (failed count: {sub.failed_payment_count})")


async def _handle_invoice_update(extracted: dict[str, Any], session) -> None:
    """Handle invoice.update (success) — extend subscription period."""
    logger.info("Processing invoice.update webhook")
    data = extracted.get("data") or extracted
    subscription_code = data.get("subscription", {}).get("subscription_code")
    amount = data.get("amount")
    status_val = data.get("status")

    if not subscription_code or status_val != "success":
        logger.info(f"invoice.update not a success charge or missing subscription: {status_val}")
        return

    from app.models.subscription import Subscription
    from sqlalchemy import select
    from datetime import datetime, timedelta

    sub = (
        await session.execute(select(Subscription).where(Subscription.paystack_subscription_id == subscription_code))
    ).scalar_one_or_none()

    if not sub:
        logger.warning(f"Subscription not found for code: {subscription_code}")
        return

    # Extend period by one month (or based on billing cycle)
    if sub.billing_cycle == "yearly":
        next_date = sub.current_period_end + timedelta(days=365)
    else:
        next_date = sub.current_period_end + timedelta(days=30)

    sub.status = "active"
    sub.subscription_status = "active"
    sub.current_period_end = next_date
    sub.next_billing_date = next_date
    sub.last_payment_date = datetime.now(timezone.utc)
    sub.last_payment_amount = (amount or 0) / 100  # kobo to naira
    sub.failed_payment_count = 0
    await session.commit()
    logger.info(f"Subscription {sub.id} renewed, next billing: {next_date}")


async def _handle_subscription_not_renew(extracted: dict[str, Any], session) -> None:
    """Handle subscription.not_renew — customer cancelled before period end."""
    logger.info("Processing subscription.not_renew webhook")
    data = extracted.get("data") or extracted
    subscription_code = data.get("subscription_code")

    if not subscription_code:
        logger.warning("subscription.not_renew missing subscription_code")
        return

    from app.models.subscription import Subscription
    from sqlalchemy import select

    sub = (
        await session.execute(select(Subscription).where(Subscription.paystack_subscription_id == subscription_code))
    ).scalar_one_or_none()

    if not sub:
        logger.warning(f"Subscription not found for code: {subscription_code}")
        return

    sub.subscription_status = "non_renewing"
    # Keep access until current_period_end
    await session.commit()
    logger.info(f"Subscription {sub.id} set to non_renewing")


async def _handle_subscription_disable(extracted: dict[str, Any], session) -> None:
    """Handle subscription.disable — subscription cancelled/completed."""
    logger.info("Processing subscription.disable webhook")
    data = extracted.get("data") or extracted
    subscription_code = data.get("subscription_code")

    if not subscription_code:
        logger.warning("subscription.disable missing subscription_code")
        return

    from app.models.subscription import Subscription
    from app.models.tenant import Tenant
    from sqlalchemy import select
    from datetime import datetime

    sub = (
        await session.execute(select(Subscription).where(Subscription.paystack_subscription_id == subscription_code))
    ).scalar_one_or_none()

    if not sub:
        logger.warning(f"Subscription not found for code: {subscription_code}")
        return

    sub.status = "cancelled"
    sub.subscription_status = "cancelled"
    sub.canceled_at = datetime.now(timezone.utc)
    await session.commit()
    logger.info(f"Subscription {sub.id} cancelled")

    # Downgrade tenant to Free tier if period has ended
    if sub.current_period_end < datetime.now(timezone.utc):
        tenant = await session.get(Tenant, sub.tenant_id)
        if tenant:
            tenant.subscription_tier = "trial"
            tenant.status = "trial"
            await session.commit()
            logger.info(f"Tenant {tenant.id} downgraded to Free tier")