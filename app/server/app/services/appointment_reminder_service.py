"""Appointment reminder service powered by APScheduler.

Scans scheduled/confirmed appointments and sends 24h and 1h reminders
to customer, staff, and owner before each appointment start time.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session_factory
from app.models.appointment import Appointment
from app.models.tenant import Tenant
from app.services.appointment_notification_service import AppointmentNotificationService

logger = logging.getLogger(__name__)

REMINDER_INTERVAL_MINUTES = 15


async def run_appointment_reminders() -> None:
    """APScheduler entrypoint: sends pending appointment reminders."""
    factory = get_session_factory()
    if factory is None:
        logger.warning("Session factory not initialized; skipping reminders")
        return

    async with factory() as session:
        result = await session.execute(select(Tenant).where(Tenant.status == "active"))
        tenants = list(result.scalars().all())

        now = datetime.now(timezone.utc)

        for tenant in tenants:
            ts = dict(tenant.settings or {})
            if not ts.get("notification_email", True):
                continue

            appts_result = await session.execute(
                select(Appointment).where(
                    Appointment.tenant_id == tenant.id,
                    Appointment.status.in_(("scheduled", "confirmed")),
                )
            )
            appts = list(appts_result.scalars().all())

            for appt in appts:
                try:
                    await _process_appointment(session, tenant, appt, now)
                except Exception as exc:
                    logger.error("Reminder error for appointment %s: %s", appt.id, exc)

            await session.commit()


async def _process_appointment(session: AsyncSession, tenant: Tenant, appt: Appointment, now: datetime) -> None:
    reminder_hours = (tenant.settings or {}).get("appointment_reminder_hours", 24)

    # Check 24h reminder window
    if not appt.reminder_24h_sent:
        window_end = now + timedelta(hours=reminder_hours)
        if now <= appt.start_time <= window_end:
            try:
                svc = AppointmentNotificationService(session)
                await svc.send_reminder(tenant.id, appt, hours_before=reminder_hours)
                appt.reminder_24h_sent = True
                logger.info("Sent %dh reminder for appointment %s", reminder_hours, appt.id)
            except Exception as exc:
                logger.error("Failed to send reminder for appointment %s: %s", appt.id, exc)

    # Check 1h reminder window
    if not appt.reminder_1h_sent:
        window_end_1h = now + timedelta(hours=1)
        if now <= appt.start_time <= window_end_1h:
            try:
                svc = AppointmentNotificationService(session)
                await svc.send_reminder(tenant.id, appt, hours_before=1)
                appt.reminder_1h_sent = True
                logger.info("Sent 1h reminder for appointment %s", appt.id)
            except Exception as exc:
                logger.error("Failed to send 1h reminder for appointment %s: %s", appt.id, exc)