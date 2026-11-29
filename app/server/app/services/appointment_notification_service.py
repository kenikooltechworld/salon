"""Appointment notification service: sends email + in-app notifications to customer, staff, and owner."""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.appointment import Appointment
from app.models.customer import Customer
from app.models.service import Service
from app.models.staff import Staff
from app.models.staff_settings import StaffSettings
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.notification import NotificationCreate
from app.services.email_service import (
    appointment_cancellation_email_html,
    appointment_completion_email_html,
    appointment_confirmation_email_html,
    appointment_no_show_email_html,
    appointment_reminder_email_html,
    appointment_rescheduled_email_html,
    send_email,
)
from app.services.notification_service import NotificationService
from app.services.tenant_settings_service import _subdomain_url

logger = logging.getLogger(__name__)


class AppointmentNotificationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.notifications = NotificationService(session)

    async def _resolve_recipients(self, tenant_id: uuid.UUID, appt: Appointment) -> dict:
        tenant = (await self.session.execute(select(Tenant).where(Tenant.id == tenant_id))).scalar_one_or_none()
        subdomain = ""
        salon_name = ""
        if tenant:
            subdomain = _subdomain_url(tenant)
            salon_name = tenant.name

        customer_email = None
        customer_name = ""
        customer_prefs = {}
        if appt.customer_id:
            try:
                cid = uuid.UUID(str(appt.customer_id))
                cust = (await self.session.execute(
                    select(Customer).where(Customer.id == cid, Customer.tenant_id == tenant_id)
                )).scalar_one_or_none()
                if cust:
                    customer_email = cust.email
                    customer_name = f"{cust.first_name or ''} {cust.last_name or ''}".strip()
                    customer_prefs = cust.notification_preferences or {}
            except (ValueError, TypeError):
                pass
        if not customer_email and appt.guest_email:
            customer_email = appt.guest_email
        if not customer_name and appt.guest_name:
            customer_name = appt.guest_name

        staff_email = None
        staff_name = ""
        staff_user_id = None
        email_reminders_enabled = True
        try:
            stid = uuid.UUID(str(appt.staff_id))
            st = (await self.session.execute(
                select(Staff).where(Staff.id == stid, Staff.tenant_id == tenant_id)
            )).scalar_one_or_none()
            if st:
                staff_user_id = st.user_id
                if staff_user_id:
                    try:
                        uid = uuid.UUID(str(staff_user_id))
                        u = (await self.session.execute(
                            select(User).where(User.id == uid, User.tenant_id == tenant_id)
                        )).scalar_one_or_none()
                        if u:
                            staff_email = u.email
                            staff_name = f"{u.first_name or ''} {u.last_name or ''}".strip()
                    except (ValueError, TypeError):
                        pass
                try:
                    sst = (await self.session.execute(
                        select(StaffSettings).where(
                            StaffSettings.tenant_id == tenant_id,
                            StaffSettings.user_id == staff_user_id,
                        )
                    )).scalar_one_or_none()
                    if sst:
                        email_reminders_enabled = sst.email_reminders
                except Exception:
                    pass
        except (ValueError, TypeError):
            pass

        owner_email = None
        if tenant and tenant.email:
            owner_email = tenant.email
        if not owner_email:
            owner = (await self.session.execute(
                select(User).where(User.tenant_id == tenant_id, User.role == "owner")
            )).scalar_one_or_none()
            if owner:
                owner_email = owner.email

        service_name = ""
        try:
            svcid = uuid.UUID(str(appt.service_id))
            svc = (await self.session.execute(
                select(Service).where(Service.id == svcid, Service.tenant_id == tenant_id)
            )).scalar_one_or_none()
            if svc:
                service_name = svc.name
        except (ValueError, TypeError):
            pass

        return {
            "tenant": tenant,
            "subdomain": subdomain,
            "salon_name": salon_name,
            "customer_email": customer_email,
            "customer_name": customer_name,
            "customer_prefs": customer_prefs,
            "staff_email": staff_email,
            "staff_name": staff_name,
            "staff_user_id": staff_user_id,
            "email_reminders_enabled": email_reminders_enabled,
            "owner_email": owner_email,
            "service_name": service_name,
            "logo_url": tenant.logo_url if tenant else None,
            "primary_color": tenant.primary_color if tenant else None,
            "secondary_color": tenant.secondary_color if tenant else None,
        }

    def _localize(self, dt: datetime, tenant: Tenant | None) -> str:
        if dt is None:
            return ""
        tz_str = "UTC"
        if tenant:
            stored = tenant.settings or {}
            tz_str = stored.get("timezone") or "UTC"
        try:
            zone = ZoneInfo(tz_str)
        except Exception:
            zone = ZoneInfo("UTC")
        try:
            return dt.astimezone(zone).strftime("%Y-%m-%d %H:%M %Z")
        except Exception:
            return dt.isoformat()

    async def _send(self, to: str | None, subject: str, html: str) -> None:
        if not to:
            return
        try:
            await send_email(to, subject, html, required=False)
        except Exception as exc:
            logger.warning("Appointment email failed to %s: %s", to, exc)

    async def _notify_in_app(self, tenant_id: uuid.UUID, recipient_id: uuid.UUID | None, title: str, content: str, appt_id: uuid.UUID, extra: dict | None = None) -> None:
        if not recipient_id:
            return
        try:
            await self.notifications.create(
                tenant_id,
                NotificationCreate(
                    recipient_id=recipient_id,
                    recipient_type="user",
                    notification_type="appointment.notification",
                    channel="in_app",
                    title=title,
                    content=content,
                    data={"appointment_id": str(appt_id), **(extra or {})},
                ),
            )
        except Exception as exc:
            logger.warning("In-app notification failed: %s", exc)

    async def send_created(self, tenant_id: uuid.UUID, appt: Appointment) -> None:
        r = await self._resolve_recipients(tenant_id, appt)
        sub = r["subdomain"]
        start_local = self._localize(appt.start_time, r["tenant"])
        end_local = self._localize(appt.end_time, r["tenant"])
        html = appointment_confirmation_email_html(
            customer_name=r["customer_name"],
            guest_name=appt.guest_name,
            salon_name=r["salon_name"],
            service_name=r["service_name"],
            staff_name=r["staff_name"],
            start_time_local=start_local,
            end_time_local=end_local,
            subdomain_url=sub,
            logo_url=r.get("logo_url"),
            primary_color=r.get("primary_color") or "#0b6cfb",
            secondary_color=r.get("secondary_color") or "#FFFFFF",
        )
        await self._send(r["customer_email"], "Appointment Confirmation", html)
        if r["staff_email"] and r.get("email_reminders_enabled", True):
            await self._send(r["staff_email"], f"New Appointment - {r['salon_name']}", html)
        await self._send(r["owner_email"], f"New Appointment - {r['salon_name']}", html)
        await self._notify_in_app(tenant_id, None, "Appointment created", f"Appointment for {start_local} was created.", appt.id)

    async def send_confirmed(self, tenant_id: uuid.UUID, appt: Appointment) -> None:
        r = await self._resolve_recipients(tenant_id, appt)
        sub = r["subdomain"]
        start_local = self._localize(appt.start_time, r["tenant"])
        end_local = self._localize(appt.end_time, r["tenant"])
        html = appointment_confirmation_email_html(
            customer_name=r["customer_name"],
            guest_name=appt.guest_name,
            salon_name=r["salon_name"],
            service_name=r["service_name"],
            staff_name=r["staff_name"],
            start_time_local=start_local,
            end_time_local=end_local,
            subdomain_url=sub,
            logo_url=r.get("logo_url"),
            primary_color=r.get("primary_color") or "#0b6cfb",
            secondary_color=r.get("secondary_color") or "#FFFFFF",
        )
        await self._send(r["customer_email"], "Appointment Confirmed", html)
        if r["staff_email"] and r.get("email_reminders_enabled", True):
            await self._send(r["staff_email"], f"Appointment Confirmed - {r['salon_name']}", html)
        await self._send(r["owner_email"], f"Appointment Confirmed - {r['salon_name']}", html)

    async def send_cancelled(self, tenant_id: uuid.UUID, appt: Appointment, reason: str) -> None:
        r = await self._resolve_recipients(tenant_id, appt)
        sub = r["subdomain"]
        start_local = self._localize(appt.start_time, r["tenant"])
        html = appointment_cancellation_email_html(
            customer_name=r["customer_name"],
            guest_name=appt.guest_name,
            salon_name=r["salon_name"],
            service_name=r["service_name"],
            staff_name=r["staff_name"],
            start_time_local=start_local,
            cancellation_reason=reason or "No reason provided",
            subdomain_url=sub,
            logo_url=r.get("logo_url"),
            primary_color=r.get("primary_color") or "#0b6cfb",
            secondary_color=r.get("secondary_color") or "#FFFFFF",
        )
        await self._send(r["customer_email"], "Appointment Cancelled", html)
        if r["staff_email"]:
            await self._send(r["staff_email"], f"Appointment Cancelled - {r['salon_name']}", html)
        await self._send(r["owner_email"], f"Appointment Cancelled - {r['salon_name']}", html)

    async def send_no_show(self, tenant_id: uuid.UUID, appt: Appointment, reason: str) -> None:
        r = await self._resolve_recipients(tenant_id, appt)
        sub = r["subdomain"]
        html = appointment_no_show_email_html(
            customer_name=r["customer_name"],
            guest_name=appt.guest_name,
            salon_name=r["salon_name"],
            service_name=r["service_name"],
            staff_name=r["staff_name"],
            no_show_reason=reason or "Marked as no-show",
            subdomain_url=sub,
            logo_url=r.get("logo_url"),
            primary_color=r.get("primary_color") or "#f59e0b",
            secondary_color=r.get("secondary_color") or "#FFFFFF",
        )
        await self._send(r["customer_email"], "Appointment No-Show", html)
        if r["staff_email"]:
            await self._send(r["staff_email"], f"Appointment No-Show - {r['salon_name']}", html)
        await self._send(r["owner_email"], f"Appointment No-Show - {r['salon_name']}", html)

    async def send_completed(self, tenant_id: uuid.UUID, appt: Appointment) -> None:
        r = await self._resolve_recipients(tenant_id, appt)
        sub = r["subdomain"]
        start_local = self._localize(appt.start_time, r["tenant"])
        end_local = self._localize(appt.end_time, r["tenant"])
        html = appointment_completion_email_html(
            customer_name=r["customer_name"],
            guest_name=appt.guest_name,
            salon_name=r["salon_name"],
            service_name=r["service_name"],
            staff_name=r["staff_name"],
            start_time_local=start_local,
            end_time_local=end_local,
            subdomain_url=sub,
            logo_url=r.get("logo_url"),
            primary_color=r.get("primary_color") or "#0b6cfb",
            secondary_color=r.get("secondary_color") or "#FFFFFF",
        )
        await self._send(r["customer_email"], "Appointment Completed", html)
        if r["staff_email"]:
            await self._send(r["staff_email"], f"Appointment Completed - {r['salon_name']}", html)
        await self._send(r["owner_email"], f"Appointment Completed - {r['salon_name']}", html)

    async def send_rescheduled(self, tenant_id: uuid.UUID, appt: Appointment, old_start: datetime, old_end: datetime) -> None:
        r = await self._resolve_recipients(tenant_id, appt)
        sub = r["subdomain"]
        new_start = self._localize(appt.start_time, r["tenant"])
        new_end = self._localize(appt.end_time, r["tenant"])
        old_start_local = self._localize(old_start, r["tenant"])
        old_end_local = self._localize(old_end, r["tenant"])
        html = appointment_rescheduled_email_html(
            customer_name=r["customer_name"],
            guest_name=appt.guest_name,
            salon_name=r["salon_name"],
            service_name=r["service_name"],
            staff_name=r["staff_name"],
            old_start_local=old_start_local,
            old_end_local=old_end_local,
            new_start_local=new_start,
            new_end_local=new_end,
            subdomain_url=sub,
            logo_url=r.get("logo_url"),
            primary_color=r.get("primary_color") or "#0b6cfb",
            secondary_color=r.get("secondary_color") or "#FFFFFF",
        )
        await self._send(r["customer_email"], "Appointment Rescheduled", html)
        if r["staff_email"] and r.get("email_reminders_enabled", True):
            await self._send(r["staff_email"], f"Appointment Rescheduled - {r['salon_name']}", html)
        await self._send(r["owner_email"], f"Appointment Rescheduled - {r['salon_name']}", html)

    async def send_reminder(self, tenant_id: uuid.UUID, appt: Appointment, hours_before: int) -> None:
        r = await self._resolve_recipients(tenant_id, appt)
        sub = r["subdomain"]
        start_local = self._localize(appt.start_time, r["tenant"])
        html = appointment_reminder_email_html(
            customer_name=r["customer_name"],
            guest_name=appt.guest_name,
            salon_name=r["salon_name"],
            service_name=r["service_name"],
            staff_name=r["staff_name"],
            start_time_local=start_local,
            hours_before=hours_before,
            subdomain_url=sub,
            logo_url=r.get("logo_url"),
            primary_color=r.get("primary_color") or "#0b6cfb",
            secondary_color=r.get("secondary_color") or "#FFFFFF",
        )
        await self._send(r["customer_email"], f"{hours_before}h Reminder: Your Appointment", html)
        if r["staff_email"] and r.get("email_reminders_enabled", True):
            await self._send(r["staff_email"], f"{hours_before}h Reminder: Upcoming Appointment", html)