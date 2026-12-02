"""Shared constants used across the backend for consistency."""
from __future__ import annotations

from dataclasses import dataclass
import re

# HTTP / cookie names
ACCESS_TOKEN_COOKIE = "access_token"
REFRESH_TOKEN_COOKIE = "refresh_token"

# Token types
TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"

# User statuses
USER_STATUS_ACTIVE = "active"
USER_STATUS_INACTIVE = "inactive"
USER_STATUS_LOCKED = "locked"

# Tenant statuses
TENANT_STATUS_ACTIVE = "active"
TENANT_STATUS_INACTIVE = "inactive"
TENANT_STATUS_SUSPENDED = "suspended"

# Roles
ROLE_OWNER = "owner"
ROLE_MANAGER = "manager"
ROLE_STAFF = "staff"
ROLE_CUSTOMER = "customer"

VALID_ROLES = (ROLE_OWNER, ROLE_MANAGER, ROLE_STAFF, ROLE_CUSTOMER)

# Appointment statuses
APPOINTMENT_STATUS_SCHEDULED = "scheduled"
APPOINTMENT_STATUS_CONFIRMED = "confirmed"
APPOINTMENT_STATUS_IN_PROGRESS = "in_progress"
APPOINTMENT_STATUS_COMPLETED = "completed"
APPOINTMENT_STATUS_CANCELLED = "cancelled"
APPOINTMENT_STATUS_NO_SHOW = "no_show"

VALID_APPOINTMENT_STATUSES = (
    APPOINTMENT_STATUS_SCHEDULED,
    APPOINTMENT_STATUS_CONFIRMED,
    APPOINTMENT_STATUS_IN_PROGRESS,
    APPOINTMENT_STATUS_COMPLETED,
    APPOINTMENT_STATUS_CANCELLED,
    APPOINTMENT_STATUS_NO_SHOW,
)

# Service statuses (boolean flags handled separately)
SERVICE_CATEGORY_DEFAULT_COLOR = "#3B82F6"

# Customer statuses
CUSTOMER_STATUS_ACTIVE = "active"
CUSTOMER_STATUS_INACTIVE = "inactive"

# Staff statuses
STAFF_STATUS_ACTIVE = "active"
STAFF_STATUS_INACTIVE = "inactive"
STAFF_STATUS_ON_LEAVE = "on_leave"
STAFF_STATUS_TERMINATED = "terminated"

# Staff payment types
PAYMENT_TYPE_HOURLY = "hourly"
PAYMENT_TYPE_DAILY = "daily"
PAYMENT_TYPE_WEEKLY = "weekly"
PAYMENT_TYPE_MONTHLY = "monthly"
PAYMENT_TYPE_COMMISSION = "commission"

# Communication preferences
COMM_PREF_EMAIL = "email"
COMM_PREF_SMS = "sms"
COMM_PREF_PHONE = "phone"
COMM_PREF_NONE = "none"

# Subscription tiers
SUBSCRIPTION_TIER_TRIAL = "trial"
SUBSCRIPTION_TIER_BASIC = "basic"
SUBSCRIPTION_TIER_PRO = "pro"
SUBSCRIPTION_TIER_ENTERPRISE = "enterprise"

# Region defaults
DEFAULT_REGION = "us-east-1"

# Limits
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
JWT_ALGORITHM_DEFAULT = "HS256"


# ──────────────────────────────────────────────────────────────────────────────
# Country / Currency / Phone configuration — single source of truth for backend.
# ──────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CountryConfig:
    code: str                    # ISO 3166-1 alpha-2, e.g. "NG", "US", "GB"
    name: str                    # e.g. "Nigeria", "United States"
    dial_code: str               # e.g. "+234", "+1", "+44"
    phone_regex: str             # regex pattern string (compiled lazily)
    currency_code: str           # e.g. "NGN", "USD", "EUR"
    currency_name: str           # e.g. "Naira", "US Dollar", "Euro"


# Default countries matching currencies already used in the system.
COUNTRIES: tuple[CountryConfig, ...] = (
    CountryConfig(
        code="NG",
        name="Nigeria",
        dial_code="+234",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="NGN",
        currency_name="Naira",
    ),
    CountryConfig(
        code="US",
        name="United States",
        dial_code="+1",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="USD",
        currency_name="US Dollar",
    ),
    CountryConfig(
        code="GB",
        name="United Kingdom",
        dial_code="+44",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="GBP",
        currency_name="British Pound",
    ),
    CountryConfig(
        code="KE",
        name="Kenya",
        dial_code="+254",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="KES",
        currency_name="Kenyan Shilling",
    ),
    CountryConfig(
        code="GH",
        name="Ghana",
        dial_code="+233",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="GHS",
        currency_name="Ghana Cedi",
    ),
    CountryConfig(
        code="ZA",
        name="South Africa",
        dial_code="+27",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="ZAR",
        currency_name="South African Rand",
    ),
    CountryConfig(
        code="IN",
        name="India",
        dial_code="+91",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="INR",
        currency_name="Indian Rupee",
    ),
    CountryConfig(
        code="CA",
        name="Canada",
        dial_code="+1",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="CAD",
        currency_name="Canadian Dollar",
    ),
    CountryConfig(
        code="AU",
        name="Australia",
        dial_code="+61",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="AUD",
        currency_name="Australian Dollar",
    ),
    CountryConfig(
        code="EG",
        name="Egypt",
        dial_code="+20",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="EGP",
        currency_name="Egyptian Pound",
    ),
    CountryConfig(
        code="MA",
        name="Morocco",
        dial_code="+212",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="MAD",
        currency_name="Moroccan Dirham",
    ),
    CountryConfig(
        code="ET",
        name="Ethiopia",
        dial_code="+251",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="ETB",
        currency_name="Ethiopian Birr",
    ),
    CountryConfig(
        code="TZ",
        name="Tanzania",
        dial_code="+255",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="TZS",
        currency_name="Tanzanian Shilling",
    ),
    CountryConfig(
        code="UG",
        name="Uganda",
        dial_code="+256",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="UGX",
        currency_name="Ugandan Shilling",
    ),
    CountryConfig(
        code="SN",
        name="Senegal",
        dial_code="+221",
        phone_regex=r"^\+?[0-9]{7,15}$",
        currency_code="XOF",
        currency_name="West African CFA Franc",
    ),
)

# Maps for quick lookup
CURRENCY_TO_COUNTRY: dict[str, CountryConfig] = {c.currency_code: c for c in COUNTRIES}
CODE_TO_COUNTRY: dict[str, CountryConfig] = {c.code: c for c in COUNTRIES}


def get_country_by_currency(currency_code: str) -> CountryConfig | None:
    """Get CountryConfig by currency code (e.g. 'NGN')."""
    return CURRENCY_TO_COUNTRY.get(currency_code)


def get_country_by_code(country_code: str) -> CountryConfig | None:
    """Get CountryConfig by ISO country code (e.g. 'NG')."""
    return CODE_TO_COUNTRY.get(country_code)


def normalise_phone(raw: str) -> str:
    """Strip spaces, dashes, parentheses; keep digits and leading +."""
    return re.sub(r"[\s\-\(\)]", "", raw).strip()


def validate_phone(raw: str, country_code: str) -> tuple[bool, str | None, str | None]:
    """
    Validate a phone number for a given country code.
    Returns (is_valid, formatted_phone_or_None, error_message_or_None).
    """
    country = get_country_by_code(country_code)
    if not country:
        return False, None, f"Unknown country code: {country_code}"

    cleaned = normalise_phone(raw)
    regex = re.compile(country.phone_regex)
    if not regex.fullmatch(cleaned):
        return (
            False,
            None,
            f"Phone must be {country.dial_code} followed by 7–15 digits (e.g. {country.dial_code}12345678)",
        )

    return True, cleaned, None


# Convenience: all supported currency codes as a tuple (used for enum validators)
SUPPORTED_CURRENCIES = tuple(CURRENCY_TO_COUNTRY.keys())
# Convenience: all supported country codes as a tuple
SUPPORTED_COUNTRIES = tuple(CODE_TO_COUNTRY.keys())

# Aliases for backwards compatibility (used by existing validators)
PHONE_REGEX_GLOBAL = r"^\+?[0-9]{7,20}$"


# ──────────────────────────────────────────────────────────────────────────────
# Public booking rate limits — centralized here for consistency
# ──────────────────────────────────────────────────────────────────────────────
PUBLIC_REQUEST_LIMIT = 100        # requests per window for public endpoints
PUBLIC_REQUEST_WINDOW = 60        # window in seconds
PUBLIC_BOOKING_CREATE_LIMIT = 10  # booking creations per window per tenant+IP
PUBLIC_BOOKING_CREATE_WINDOW = 60
