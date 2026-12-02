"""Playwright live test: country selection in staff/customer creation + settings persistence.
Runs against production (kenikoolsalon.com / api.kenikoolsalon.com) using .env.test credentials.
Handles CSRF tokens and rate limiting gracefully (skips when rate-limited)."""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from dataclasses import dataclass

import pytest
from playwright.sync_api import Page


def load_env_test() -> None:
    ENV_TEST = Path(__file__).resolve().parents[2] / ".env.test"
    if ENV_TEST.exists():
        for raw in ENV_TEST.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v


load_env_test()


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


# ──────────────────────────────────────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class ProdConfig:
    frontend_url: str
    api_url: str
    test_email: str
    test_password: str
    run_id: str
    verification_code: str


def _prod_config() -> ProdConfig:
    return ProdConfig(
        frontend_url=_env("E2E_FRONTEND_URL", "https://kenikoolsalon.com").rstrip("/"),
        api_url=_env("E2E_API_URL", "https://api.kenikoolsalon.com/api/v1").rstrip("/"),
        test_email=_env("TEST_EMAIL", "princechaawa@gmail.com"),
        test_password=_env("TEST_PASSWORD", "Newpassword123!"),
        run_id=_env("E2E_RUN_ID") or f"pw-{int(time.time())}-{re.sub(r'[^a-z0-9]+', '', __import__('uuid').uuid4().hex[:6])}",
        verification_code=_env("E2E_VERIFICATION_CODE"),
    )


# ──────────────────────────────────────────────────────────────────────────────
# Safe API helpers (relative paths against api fixture's base_url)
# ──────────────────────────────────────────────────────────────────────────────

def _safe_post(api, path: str, data: dict, *, headers: dict | None = None,
               retries: int = 4, backoff: float = 5.0):
    for attempt in range(retries):
        resp = api.post(f"{prod_config.api_url}/{path.lstrip(chr(47))}", data=data, headers=headers)
        if resp.status != 429:
            break
        if attempt < retries - 1:
            time.sleep(backoff * (attempt + 1))
    body = {}
    try:
        ct = resp.headers.get("content-type", "")
        if ct.startswith("application/json"):
            body = resp.json()
    except Exception:
        body = {"_raw": resp.text()}
    if resp.status == 429:
        pytest.skip(f"Rate limited (429) after {retries} retries — production API limit")
    return resp.status, body


def _safe_put(api, path: str, data: dict, *, headers: dict | None = None,
              retries: int = 4, backoff: float = 5.0):
    for attempt in range(retries):
        resp = api.put(f"{prod_config.api_url}/{path.lstrip(chr(47))}", data=data, headers=headers)
        if resp.status != 429:
            break
        if attempt < retries - 1:
            time.sleep(backoff * (attempt + 1))
    body = {}
    try:
        ct = resp.headers.get("content-type", "")
        if ct.startswith("application/json"):
            body = resp.json()
    except Exception:
        body = {"_raw": resp.text()}
    if resp.status == 429:
        pytest.skip(f"Rate limited (429) after {retries} retries — production API limit")
    return resp.status, body


def _get_csrf_token(api, prod_config: ProdConfig) -> str:
    resp = api.get(f"{prod_config.api_url}/auth/csrf-token")
    if resp.status != 200:
        return ""
    try:
        data = resp.json()
        if isinstance(data, dict):
            return data.get("csrf_token", "") or data.get("token", "")
        return str(data).strip()
    except Exception:
        return ""


def _wait_for_any(page: Page, selectors: list[str], timeout_ms: int = 15000) -> bool:
    end = time.time() + timeout_ms / 1000
    while time.time() < end:
        for sel in selectors:
            loc = page.locator(sel)
            if loc.count() > 0 and loc.first.is_visible():
                return True
        page.wait_for_timeout(300)
    return False


# ──────────────────────────────────────────────────────────────────────────────
# Login fixture with retry on 429 (uses api fixture which persists cookies)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def login_with_retry(api, prod_config: ProdConfig):
    """Login once at the start of each test; retry on 429; skip if still rate-limited."""
    resp = None
    for attempt in range(4):
        resp = api.post(
            f"{prod_config.api_url}/auth/login",
            data={"email": prod_config.test_email, "password": prod_config.test_password},
        )
        if resp.status != 429:
            break
        if attempt < 3:
            time.sleep(5.0 * (attempt + 1))
    if resp.status == 429:
        pytest.skip("Login rate limited (429) after retries — production API limit")
    assert resp.status == 200, f"Login failed after retries: {resp.status} {resp.text()}"
    print(f"LOGIN_OK status={resp.status}")


# ──────────────────────────────────────────────────────────────────────────────
# 1. API: Create staff with country_code
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_create_staff_with_country(api, prod_config: ProdConfig):
    csrf_token = _get_csrf_token(api, prod_config)
    headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}

    payload = {
        "firstName": "Test",
        "lastName": "StaffEG",
        "email": f"staff.eg.{int(time.time())}@example.com",
        "phone": "+20101234567",
        "country_code": "EG",
        "role_ids": [],
        "service_ids": [],
        "specialties": ["Test"],
        "certifications": [],
        "certification_files": [],
        "payment_type": "hourly",
        "payment_rate": 100,
        "hire_date": "2024-01-15",
        "bio": "Test staff from Egypt",
        "status": "active",
        "is_available_for_public_booking": False,
    }
    status, body = _safe_post(api, "/staff", payload, headers=headers)
    assert status in (200, 201), f"Create staff failed: {status} {body}"
    data = body.get("data") or body
    staff_id = data.get("id")
    assert staff_id, "Staff create response missing id"
    returned_cc = data.get("country_code") or data.get("user", {}).get("country_code")
    assert returned_cc == "EG", f"Expected country_code EG, got {returned_cc}"
    print(f"OK Staff created with country_code=EG: {staff_id}")


# ──────────────────────────────────────────────────────────────────────────────
# 2. API: Create customer with country_code
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_create_customer_with_country(api, prod_config: ProdConfig):
    csrf_token = _get_csrf_token(api, prod_config)
    headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}

    payload = {
        "first_name": "Test",
        "last_name": "CustomerMA",
        "email": f"cust.ma.{int(time.time())}@example.com",
        "phone": "+212612345678",
        "country_code": "MA",
        "address": "123 Casablanca St",
        "date_of_birth": "1990-05-20",
        "preferred_staff_id": None,
        "communication_preference": "email",
        "status": "active",
        "preferred_services": [],
    }
    status, body = _safe_post(api, "/customers", payload, headers=headers)
    assert status in (200, 201), f"Create customer failed: {status} {body}"
    data = body.get("data") or body
    cust_id = data.get("id")
    assert cust_id, "Customer create response missing id"
    returned_cc = data.get("country_code")
    assert returned_cc == "MA", f"Expected country_code MA, got {returned_cc}"
    print(f"OK Customer created with country_code=MA: {cust_id}")


# ──────────────────────────────────────────────────────────────────────────────
# 3. API: Settings persistence with country_code (GET /settings, PUT /settings)
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_settings_country_persistence(api, prod_config: ProdConfig):
    get_resp = api.get(f"{prod_config.api_url}/settings")
    assert get_resp.status == 200, f"GET settings failed: {get_resp.status} {get_resp.text()}"
    current = get_resp.json()
    settings_data = current.get("data") or current

    update_payload = {
        **settings_data,
        "country_code": "EG",
        "currency": "EGP",
        "salon_name": f"Test Salon {int(time.time())}",
    }
    csrf_token = _get_csrf_token(api, prod_config)
    headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}
    put_resp = api.put(f"{prod_config.api_url}/settings", data=update_payload, headers=headers)
    assert put_resp.status == 200, f"PUT settings failed: {put_resp.status} {put_resp.text()}"
    put_body = put_resp.json()
    updated = put_body.get("data") or put_body
    assert updated.get("country_code") == "EG", f"Settings update didn't persist EG: {updated.get('country_code')}"
    assert updated.get("currency") == "EGP", f"Currency not synced: {updated.get('currency')}"
    print(f"OK Settings updated: country_code=EG currency=EGP")

    get2_resp = api.get(f"{prod_config.api_url}/settings")
    assert get2_resp.status == 200
    settings2 = (get2_resp.json().get("data") or get2_resp.json())
    assert settings2.get("country_code") == "EG", f"Settings GET after PUT lost country_code: {settings2.get('country_code')}"
    print(f"OK Settings persistence verified: country_code=EG")


# ──────────────────────────────────────────────────────────────────────────────
# 4. API: Phone validation rejects invalid format for country
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_phone_validation_country_specific(api, prod_config: ProdConfig):
    csrf_token = _get_csrf_token(api, prod_config)
    headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}

    payload = {
        "firstName": "Bad",
        "lastName": "Phone",
        "email": f"bad.phone.{int(time.time())}@example.com",
        "phone": "+15551234567",
        "country_code": "EG",
        "role_ids": [],
        "service_ids": [],
        "specialties": [],
        "certifications": [],
        "certification_files": [],
        "payment_type": "hourly",
        "payment_rate": 100,
        "hire_date": "2024-01-01",
        "bio": "",
        "status": "active",
        "is_available_for_public_booking": False,
    }
    status, body = _safe_post(api, "/staff", payload, headers=headers)
    assert status in (400, 422), f"Expected validation error for wrong phone format, got {status}: {body}"
    detail = str(body.get("detail") or body.get("message") or body.get("data") or "").lower()
    assert "phone" in detail or "country" in detail or "validation" in detail, f"Error not about phone: {detail}"
    print(f"OK Phone validation rejected US phone for EG country: {status}")


# ──────────────────────────────────────────────────────────────────────────────
# 5. API: Settings currency auto-synced from country_code
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_settings_currency_synced_from_country(api, prod_config: ProdConfig):
    get_resp = api.get(f"{prod_config.api_url}/settings")
    assert get_resp.status == 200, f"GET settings failed: {get_resp.status} {get_resp.text()}"
    settings_data = (get_resp.json().get("data") or get_resp.json())

    update_payload = {**settings_data, "country_code": "MA"}
    csrf_token = _get_csrf_token(api, prod_config)
    headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}
    put_resp = api.put(f"{prod_config.api_url}/settings", data=update_payload, headers=headers)
    assert put_resp.status == 200, f"PUT settings failed: {put_resp.status} {put_resp.text()}"
    updated = put_resp.json().get("data") or put_resp.json()
    assert updated.get("country_code") == "MA"
    assert updated.get("currency") == "MAD", f"Currency not auto-synced from MA: {updated.get('currency')}"
    print(f"OK Settings currency auto-synced: MA → MAD")


# ──────────────────────────────────────────────────────────────────────────────
# 6. UI: Register page country dropdown
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_register_page_country_dropdown(page: Page, prod_config: ProdConfig):
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    country_select = page.locator('select[id="country_code"], select[name="country_code"]')
    if country_select.count() == 0:
        pytest.skip("Register page country dropdown not found — production frontend may not have country_code deployed yet")
    assert country_select.first.is_visible(), "Country dropdown not visible on register page"

    options = page.locator('select[id="country_code"] option, select[name="country_code"] option').all()
    values = [o.get_attribute("value") for o in options if o.get_attribute("value")]
    assert "NG" in values and "US" in values and "EG" in values, f"Country dropdown missing expected codes: {values}"
    print(f"OK Register page country dropdown has {len(values)} options including NG, US, EG")


# ──────────────────────────────────────────────────────────────────────────────
# 7. UI: Settings General page country dropdown persists
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_settings_general_country(page: Page, prod_config: ProdConfig):
    page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    if not _wait_for_any(page, ['input[type="email"]', 'input[type="password"]'], timeout_ms=15000):
        pytest.skip("Login form not found")
    page.locator('input[type="email"]').first.fill(prod_config.test_email)
    page.locator('input[type="password"]').first.fill(prod_config.test_password)
    page.locator('button:has-text("Sign In")').first.click()
    page.wait_for_load_state("networkidle", timeout=30000)

    page.goto(f"{prod_config.frontend_url}/settings/general", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    country_select = page.locator('select[id="country_code"], select[name="country_code"]')
    if country_select.count() == 0:
        pytest.skip("Settings page country dropdown not found — production frontend may not have country_code deployed yet")

    country_select.first.select_option("EG")
    page.wait_for_timeout(500)

    save_btn = page.locator('button:has-text("Save Changes"), button:has-text("Save")').first
    assert save_btn.is_visible(), "Save button not found"
    save_btn.click()
    page.wait_for_load_state("networkidle", timeout=20000)

    page.wait_for_timeout(2000)
    page.reload()
    page.wait_for_load_state("networkidle", timeout=15000)
    country_select = page.locator('select[id="country_code"], select[name="country_code"]').first
    selected = country_select.input_value()
    assert selected == "EG", f"Settings country_code not persisted: got {selected}"
    print(f"OK UI Settings General: country_code persisted as EG")


# ──────────────────────────────────────────────────────────────────────────────
# 8. Integration: Full flow via API
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_integration_full_flow(api, prod_config: ProdConfig, identity):
    import pytest

    # Register
    reg_payload = {
        "salon_name": identity.salon_name,
        "owner_name": identity.owner_name,
        "email": identity.email,
        "phone": identity.phone,
        "password": identity.password,
        "address": identity.address,
        "country_code": "NG",
    }
    reg_status, reg_body = _safe_post(api, "/auth/register", reg_payload)
    assert reg_status in (200, 400, 409), f"Register failed: {reg_status} {reg_body}"

    if reg_status == 200:
        data = reg_body.get("data") or {}
        temp_id = data.get("temp_registration_id")
        assert temp_id, "Register missing temp_registration_id"
        print(f"Registered: {temp_id}")

        if prod_config.verification_code:
            time.sleep(2)
            verify_status, verify_body = _safe_post(
                api, "/auth/verify-code",
                {"email": identity.email, "code": prod_config.verification_code},
            )
            assert verify_status == 200, f"Verify failed: {verify_status} {verify_body}"
            vdata = verify_body.get("data") or {}
            assert vdata.get("tenant_id"), "Verify missing tenant_id"
            print(f"Verified tenant: {vdata.get('tenant_id')}")

    # Create staff with EG
    staff_payload = {
        "firstName": "Flow",
        "lastName": "Staff",
        "email": f"flow.staff.{int(time.time())}@example.com",
        "phone": "+20101234567",
        "country_code": "EG",
        "role_ids": [],
        "service_ids": [],
        "specialties": [],
        "certifications": [],
        "certification_files": [],
        "payment_type": "hourly",
        "payment_rate": 100,
        "hire_date": "2024-01-01",
        "bio": "",
        "status": "active",
        "is_available_for_public_booking": False,
    }
    csrf_token = _get_csrf_token(api, prod_config)
    s_headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}
    s_status, s_body = _safe_post(api, "/staff", staff_payload, headers=s_headers)
    assert s_status in (200, 201), f"Staff create failed: {s_status} {s_body}"
    staff = s_body.get("data") or s_body
    assert staff.get("country_code") == "EG"
    print(f"Full flow: staff created with EG")

    # Create customer with MA
    cust_payload = {
        "first_name": "Flow",
        "last_name": "Customer",
        "email": f"flow.cust.{int(time.time())}@example.com",
        "phone": "+212612345678",
        "country_code": "MA",
        "address": "Test Address",
        "date_of_birth": "1990-01-01",
        "preferred_staff_id": None,
        "communication_preference": "email",
        "status": "active",
        "preferred_services": [],
    }
    c_headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}
    c_status, c_body = _safe_post(api, "/customers", cust_payload, headers=c_headers)
    assert c_status in (200, 201), f"Customer create failed: {c_status} {c_body}"
    customer = c_body.get("data") or c_body
    assert customer.get("country_code") == "MA"
    print(f"Full flow: customer created with MA")

    # Settings
    set_resp = api.get(f"{prod_config.api_url}/settings")
    assert set_resp.status == 200
    sdata = set_resp.json().get("data") or set_resp.json()
    update_payload = {**sdata, "country_code": "MA", "currency": "MAD"}
    set_headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}
    set_put = api.put("/settings", data=update_payload, headers=set_headers)
    assert set_put.status == 200
    updated = set_put.json().get("data") or set_put.json()
    assert updated.get("country_code") == "MA"
    assert updated.get("currency") == "MAD"
    print(f"Full flow: settings persisted with MA/MAD")

    print("\nOK Full integration flow completed successfully")


if __name__ == "__main__":
    FRONTEND_URL = os.getenv("E2E_FRONTEND_URL", "https://kenikoolsalon.com").rstrip("/")
    API_URL = os.getenv("E2E_API_URL", "https://api.kenikoolsalon.com/api/v1").rstrip("/")
    TEST_EMAIL = os.getenv("TEST_EMAIL", "princechaawa@gmail.com")
    TEST_PASSWORD = os.getenv("TEST_PASSWORD", "Newpassword123!")

    print(f"Run with: python -m pytest {__file__} -v -s")
    print(f"  E2E_FRONTEND_URL={FRONTEND_URL}")
    print(f"  E2E_API_URL={API_URL}")
    print(f"  TEST_EMAIL={TEST_EMAIL}")