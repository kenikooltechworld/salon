"""Email sending service using Resend."""
from __future__ import annotations

import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

RESEND_URL = "https://api.resend.com/emails"
DEFAULT_PLATFORM_LOGO_URL = "https://kenikoolsalon.com/kenikool_salon_logo.png"


def _platform_logo_url() -> str:
    explicit = (getattr(settings, "platform_logo_url", "") or "").strip()
    if explicit:
        return explicit
    frontend = (settings.frontend_url or "https://kenikoolsalon.com").rstrip("/")
    return f"{frontend}/kenikool_salon_logo.png" if frontend else DEFAULT_PLATFORM_LOGO_URL


def wrap_email_html(
    title: str,
    body_html: str,
    *,
    logo_url: str | None = None,
    preheader: str | None = None,
    primary_color: str = "#0b6cfb",
    secondary_color: str = "#FFFFFF",
) -> str:
    logo = (logo_url or _platform_logo_url() or "").strip()
    preheader_html = (
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent">{preheader}</div>'
        if preheader
        else ""
    )
    logo_html = (
        f'<div style="text-align:center;margin-bottom:20px"><img src="{logo}" alt="Kenikool Salon" style="max-width:180px;height:auto;display:inline-block" /></div>'
        if logo
        else ""
    )
    return f"""
    <div style="font-family:Arial,sans-serif;background:#f6f7fb;padding:32px">
      {preheader_html}
      <div style="max-width:600px;margin:0 auto;background:#ffffff;border:1px solid #e5e7eb;border-radius:12px;padding:32px">
        {logo_html}
        <h2 style="margin:0 0 16px;color:#111827;font-size:24px;line-height:1.3">{title}</h2>
        <div style="color:#374151;font-size:15px;line-height:1.6">
          {body_html}
        </div>
        <hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0 16px" />
        <p style="margin:0;color:#6b7280;font-size:12px;line-height:1.5;text-align:center">Kenikool Salon</p>
      </div>
    </div>
    """  # noqa: E501


class EmailDeliveryError(RuntimeError):
    pass


async def send_email(to: str, subject: str, html: str, *, required: bool = False) -> bool:
    """Send an email via Resend. Returns True on success."""
    if not settings.resend_api_key:
        msg = "RESEND_API_KEY not configured"
        if required:
            raise EmailDeliveryError(msg)
        logger.warning("%s; email not sent to %s", msg, to)
        return False

    payload = {
        "from": settings.email_from,
        "to": [to],
        "subject": subject,
        "html": html,
    }
    headers = {"Authorization": f"Bearer {settings.resend_api_key}"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(RESEND_URL, json=payload, headers=headers)
        if resp.status_code in (200, 201):
            logger.info("Email sent to %s: %s", to, subject)
            return True
        logger.error("Resend failed (%s): %s", resp.status_code, resp.text)
        if required:
            raise EmailDeliveryError("Email provider rejected the request")
        return False
    except EmailDeliveryError:
        raise
    except Exception as exc:
        logger.error("Email send error to %s: %s", to, exc)
        if required:
            raise EmailDeliveryError("Unable to deliver email") from exc
        return False


def verification_email_html(code: str) -> str:
    return wrap_email_html(
        "Verify your email",
        f"""
      <p>Your verification code is:</p>
      <div style="font-size:32px;font-weight:bold;letter-spacing:8px;padding:16px;background:#f3f4f6;border-radius:8px;text-align:center;color:#111827">{code}</div>
      <p>This code expires in 24 hours.</p>
      <p>If you did not request this, ignore this email.</p>
    """,
        preheader="Your Kenikool verification code",
    )


def password_reset_email_html(code: str) -> str:
    return wrap_email_html(
        "Reset your password",
        f"""
      <p>Your password reset code is:</p>
      <div style="font-size:32px;font-weight:bold;letter-spacing:8px;padding:16px;background:#f3f4f6;border-radius:8px;text-align:center;color:#111827">{code}</div>
      <p>This code expires in 1 hour.</p>
      <p>If you did not request this, ignore this email.</p>
    """,
        preheader="Your Kenikool password reset code",
    )


def welcome_email_html(
    owner_name: str,
    salon_name: str,
    login_url: str,
    primary_color: str = "#0b6cfb",
    secondary_color: str = "#FFFFFF",
    logo_url: str | None = None,
) -> str:
    safe_owner = owner_name or "there"
    safe_salon = salon_name or "your salon"
    return wrap_email_html(
        f"Welcome to Kenikool, {safe_owner}!",
        f"""
      <p>Your salon <strong>{safe_salon}</strong> is ready.</p>
      <p>You can log in and start setting up staff, services, and bookings.</p>
      <p><a href="{login_url}" style="display:inline-block;padding:12px 18px;background:{primary_color};color:#fff;text-decoration:none;border-radius:8px">Go to Dashboard</a></p>
      <p style="color:#555;font-size:14px">If you did not create this account, please contact support.</p>
      """,
        preheader=f"Your salon {safe_salon} is ready",
        primary_color=primary_color,
        secondary_color=secondary_color,
        logo_url=logo_url,
    )
def account_recovery_email_html(link: str, ttl_hours: int, *, primary_color: str = "#0b6cfb", secondary_color: str = "#FFFFFF") -> str:
    return wrap_email_html(
        "Recover your salon account",
        f"""
      <p>We received a request to recover your Kenikool Salon account.</p>
      <p><a href="{link}" style="display:inline-block;padding:12px 18px;background:{primary_color};color:#fff;text-decoration:none;border-radius:8px">Recover account</a></p>
      <p style="color:#555;font-size:14px">Or copy this link:<br><span style="word-break:break-all">{link}</span></p>
      <p style="color:#555;font-size:14px">This link expires in {ttl_hours} hours. If you did not request this, ignore this email.</p>
    """,
        primary_color=primary_color,
        secondary_color=secondary_color,
    )

# Appointment email templates


def appointment_confirmation_email_html(
    *,
    customer_name: str,
    guest_name: str | None,
    salon_name: str,
    service_name: str,
    staff_name: str,
    start_time_local: str,
    end_time_local: str,
    subdomain_url: str,
    logo_url: str | None = None,
    primary_color: str = "#0b6cfb",
    secondary_color: str = "#FFFFFF",
) -> str:
    safe_customer = customer_name or ""
    safe_guest = guest_name or ""
    safe_staff = staff_name or "your staff"
    return wrap_email_html(
        "Appointment Confirmation",
        f"""
      <p>Hi {safe_customer},</p>
      <p>Your appointment has been confirmed.</p>
      <div style="background:#f9fafb;border-left:4px solid {primary_color};padding:20px;margin:25px 0">
        <p><strong>Salon:</strong> {salon_name}</p>
        <p><strong>Service:</strong> {service_name}</p>
        <p><strong>Staff:</strong> {safe_staff}</p>
        <p><strong>Date & Time:</strong> {start_time_local} - {end_time_local}</p>
      </div>
      <p>Please arrive 10 minutes before your appointment time.</p>
      <p><a href="{subdomain_url}/booking/confirm" style="display:inline-block;padding:12px 18px;background:{primary_color};color:#fff;text-decoration:none;border-radius:8px">View Details</a></p>
      """,
        preheader="Your appointment is confirmed",
        primary_color=primary_color,
        secondary_color=secondary_color,
        logo_url=logo_url,
    )


def appointment_cancellation_email_html(
    *,
    customer_name: str,
    guest_name: str | None,
    salon_name: str,
    service_name: str | None,
    staff_name: str | None,
    start_time_local: str | None,
    cancellation_reason: str,
    subdomain_url: str,
    logo_url: str | None = None,
    primary_color: str = "#0b6cfb",
    secondary_color: str = "#FFFFFF",
) -> str:
    safe_customer = customer_name or ""
    safe_guest = guest_name or ""
    safe_staff = staff_name or "your staff"
    safe_service = service_name or ""
    return wrap_email_html(
        "Appointment Cancelled",
        f"""
      <p>Hi {safe_customer},</p>
      <p>Your appointment has been cancelled.</p>
      <div style="background:#f9fafb;border-left:4px solid #ef4444;padding:20px;margin:25px 0">
        <p><strong>Salon:</strong> {salon_name}</p>
        <p><strong>Service:</strong> {safe_service}</p>
        <p><strong>Staff:</strong> {safe_staff}</p>
        <p><strong>Original Time:</strong> {start_time_local or "N/A"}</p>
        <p><strong>Reason:</strong> {cancellation_reason}</p>
      </div>
      <p>Would you like to rebook? <a href="{subdomain_url}/booking" style="display:inline-block;padding:12px 18px;background:#10b981;color:#fff;text-decoration:none;border-radius:8px">Book Appointment</a></p>
      """,
        preheader="Your appointment was cancelled",
        primary_color=primary_color,
        secondary_color=secondary_color,
        logo_url=logo_url,
    )


def appointment_no_show_email_html(
    *,
    customer_name: str,
    guest_name: str | None,
    salon_name: str,
    service_name: str | None,
    staff_name: str | None,
    no_show_reason: str,
    subdomain_url: str,
    logo_url: str | None = None,
    primary_color: str = "#f59e0b",
    secondary_color: str = "#FFFFFF",
) -> str:
    safe_customer = customer_name or ""
    safe_guest = guest_name or ""
    safe_staff = staff_name or "your staff"
    safe_service = service_name or ""
    return wrap_email_html(
        "Appointment Marked as No-Show",
        f"""
      <p>Hi {safe_customer},</p>
      <p>Your appointment has been marked as a no-show.</p>
      <div style="background:#f9fafb;border-left:4px solid {primary_color};padding:20px;margin:25px 0">
        <p><strong>Salon:</strong> {salon_name}</p>
        <p><strong>Service:</strong> {safe_service}</p>
        <p><strong>Staff:</strong> {safe_staff}</p>
        <p><strong>Reason:</strong> {no_show_reason}</p>
      </div>
      <p>Would you like to reschedule? <a href="{subdomain_url}/booking" style="display:inline-block;padding:12px 18px;background:#10b981;color:#fff;text-decoration:none;border-radius:8px">Book Appointment</a></p>
      """,
        preheader="Your appointment was marked as no-show",
        primary_color=primary_color,
        secondary_color=secondary_color,
        logo_url=logo_url,
    )


def appointment_completion_email_html(
    *,
    customer_name: str,
    guest_name: str | None,
    salon_name: str,
    service_name: str | None,
    staff_name: str | None,
    start_time_local: str | None,
    end_time_local: str | None,
    subdomain_url: str,
    logo_url: str | None = None,
    primary_color: str = "#0b6cfb",
    secondary_color: str = "#FFFFFF",
) -> str:
    safe_customer = customer_name or ""
    safe_guest = guest_name or ""
    safe_staff = staff_name or "your staff"
    safe_service = service_name or ""
    safe_start = start_time_local or ""
    safe_end = end_time_local or ""
    return wrap_email_html(
        "Appointment Completed",
        f"""
      <p>Hi {safe_customer},</p>
      <p>Your appointment has been marked as completed.</p>
      <div style="background:#f9fafb;border-left:4px solid #10b981;padding:20px;margin:25px 0">
        <p><strong>Salon:</strong> {salon_name}</p>
        <p><strong>Service:</strong> {safe_service}</p>
        <p><strong>Staff:</strong> {safe_staff}</p>
        <p><strong>Date & Time:</strong> {safe_start} - {safe_end}</p>
      </div>
      <p>Thank you for visiting us!</p>
      <p>Would you like to leave a review? <a href="{subdomain_url}/review" style="display:inline-block;padding:12px 18px;background:#10b981;color:#fff;text-decoration:none;border-radius:8px">Leave a Review</a></p>
      """,
        preheader="Your appointment was completed",
        primary_color=primary_color,
        secondary_color=secondary_color,
        logo_url=logo_url,
    )


def appointment_reminder_email_html(
    *,
    customer_name: str,
    guest_name: str | None,
    salon_name: str,
    service_name: str | None,
    staff_name: str | None,
    start_time_local: str,
    hours_before: int,
    subdomain_url: str,
    logo_url: str | None = None,
    primary_color: str = "#0b6cfb",
    secondary_color: str = "#FFFFFF",
) -> str:
    safe_customer = customer_name or ""
    safe_guest = guest_name or ""
    safe_staff = staff_name or "your staff"
    safe_service = service_name or ""
    return wrap_email_html(
        f"{hours_before}-Hour Appointment Reminder",
        f"""
      <p>Hi {safe_customer},</p>
      <p>This is a reminder about your upcoming appointment.</p>
      <div style="background:#f9fafb;border-left:4px solid {primary_color};padding:20px;margin:25px 0">
        <p><strong>Salon:</strong> {salon_name}</p>
        <p><strong>Service:</strong> {safe_service}</p>
        <p><strong>Staff:</strong> {safe_staff}</p>
        <p><strong>Date & Time:</strong> {start_time_local}</p>
      </div>
      <p>Please arrive 10 minutes before your appointment time.</p>
      <p>We look forward to seeing you!</p>
      """,
        preheader=f"Reminder: Your appointment in {hours_before}h",
        primary_color=primary_color,
        secondary_color=secondary_color,
        logo_url=logo_url,
    )


def appointment_rescheduled_email_html(
    *,
    customer_name: str,
    guest_name: str | None,
    salon_name: str,
    service_name: str | None,
    staff_name: str | None,
    old_start_local: str,
    old_end_local: str,
    new_start_local: str,
    new_end_local: str,
    subdomain_url: str,
    logo_url: str | None = None,
    primary_color: str = "#0b6cfb",
    secondary_color: str = "#FFFFFF",
) -> str:
    safe_customer = customer_name or ""
    safe_guest = guest_name or ""
    safe_staff = staff_name or "your staff"
    safe_service = service_name or ""
    return wrap_email_html(
        "Appointment Rescheduled",
        f"""
      <p>Hi {safe_customer},</p>
      <p>Your appointment has been rescheduled.</p>
      <div style="background:#f9fafb;border-left:4px solid #8b5cf6;padding:20px;margin:25px 0">
        <p><strong>Salon:</strong> {salon_name}</p>
        <p><strong>Service:</strong> {safe_service}</p>
        <p><strong>Staff:</strong> {safe_staff}</p>
        <p><strong>Previous Time:</strong> {old_start_local} - {old_end_local}</p>
        <p><strong>New Time:</strong> {new_start_local} - {new_end_local}</p>
      </div>
      <p>Please confirm your availability for the new time.</p>
      <a href="{subdomain_url}/booking/confirm" style="display:inline-block;padding:12px 18px;background:#8b5cf6;color:#fff;text-decoration:none;border-radius:8px">View Appointment</a>
      """,
        preheader="Your appointment was rescheduled",
        primary_color=primary_color,
        secondary_color=secondary_color,
        logo_url=logo_url,
    )
