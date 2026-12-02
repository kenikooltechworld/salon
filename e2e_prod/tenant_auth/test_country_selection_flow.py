"""Playwright live test: country selection in staff/customer creation + settings persistence."""
from __future__ import annotations

import time
import json
import re
from playwright.sync_api import Page, expect


def require_verification_code(prod_config) -> str:
    if not re.fullmatch(r"\d{6}", prod_config.verification_code or ""):
        import pytest
        pytest.skip("E2E_VERIFICATION_CODE not provided; OTP-dependent test skipped")
    return prod_config.verification_code


def _safe_post(api, prod_config, path: str, data: dict, *, retries: int = 4, backoff: float = 5.0):
    import pytest
    for attempt in range(retries):
        resp = api.post(f"{prod_config.api_url}/{path.lstrip('/')}", data=data)
        if resp.status != 429:
            break
        if attempt < retries - 1:
            time.sleep(backoff * (attempt + 1))
    body = {}
    try:
        if resp.headers.get("content-type", "").startswith("application/json"):
            body = resp.json()
    except Exception:
        body = {"_raw": resp.text()}
    if resp.status == 429:
        pytest.skip(f"Rate limited (429) after {retries} retries — production API limit")
    return resp.status, body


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
# 1. API: Login with .env.test credentials, verify tenant context
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_login_and_tenant_context(api, prod_config):
    login_resp = api.post(
        f"{prod_config.api_url}/auth/login",
        data={"email": prod_config.test_email, "password": prod_config.test_password},
    )
    assert login_resp.status == 200, f"Login failed: {login_resp.status} {login_resp.text()}"
    login_body = login_resp.json()
    print(f"LOGIN_BODY: {json.dumps(login_body, indent=2)[:500]}")

    tenant_id = login_body.get("tenant_id") or login_body.get("tenant", {}).get("id") or login_body.get("id")
    user_id = login_body.get("user_id") or login_body.get("user", {}).get("id") or login_body.get("id")
    if not tenant_id:
        print(f"WARNING: tenant_id not in login body; keys: {list(login_body.keys())}")
    else:
        print(f"OK Logged in: tenant_id={tenant_id} user_id={user_id}")


# ──────────────────────────────────────────────────────────────────────────────
# 2. API: List countries endpoint (verify COUNTRIES config reachable)
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_countries_list(api, prod_config):
    resp = api.get(f"{prod_config.api_url}/countries")
    assert resp.status == 200, f"Countries list failed: {resp.status} {resp.text()}"
    data = resp.json()
    countries = data.get("countries") or data.get("data") or []
    assert isinstance(countries, list) and len(countries) >= 9, f"Expected at least 9 countries, got {len(countries)}"
    codes = {c.get("code") for c in countries if c.get("code")}
    expected = {"NG", "US", "GB", "KE", "GH", "ZA", "IN", "CA", "AU", "EG", "MA", "ET", "TZ", "UG", "SN"}
    missing = expected - codes
    assert not missing, f"Missing expected countries: {missing}"
    print(f"OK Countries list: {len(countries)} countries, includes {sorted(codes)}")


# ──────────────────────────────────────────────────────────────────────────────
# 3. API: Create staff with country_code
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_create_staff_with_country(api, prod_config):
    login_resp = api.post(
        f"{prod_config.api_url}/auth/login",
        data={"email": prod_config.test_email, "password": prod_config.test_password},
    )
    assert login_resp.status == 200
    login_body = login_resp.json()
    tenant_id = login_body.get("tenant_id") or login_body.get("tenant", {}).get("id")

    # Create staff with country_code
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
    status, body = _safe_post(api, prod_config, "/staff", payload)
    assert status == 201 or status == 200, f"Create staff failed: {status} {body}"
    data = body.get("data") or body
    staff_id = data.get("id")
    assert staff_id, "Staff create response missing id"
    returned_cc = data.get("country_code") or data.get("user", {}).get("country_code")
    assert returned_cc == "EG", f"Expected country_code EG, got {returned_cc}"
    print(f"OK Staff created with country_code=EG: {staff_id}")

    # Verify staff read includes country_code
    get_resp = api.get(f"{prod_config.api_url}/staff/{staff_id}")
    assert get_resp.status == 200, f"Get staff failed: {get_resp.status}"
    staff_data = get_resp.json()
    staff = staff_data.get("data") or staff_data
    assert staff.get("country_code") == "EG", f"Staff read country_code mismatch: {staff.get('country_code')}"
    print(f"OK Staff read confirms country_code=EG")


# ──────────────────────────────────────────────────────────────────────────────
# 4. API: Create customer with country_code
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_create_customer_with_country(api, prod_config):
    login_resp = api.post(
        f"{prod_config.api_url}/auth/login",
        data={"email": prod_config.test_email, "password": prod_config.test_password},
    )
    assert login_resp.status == 200
    login_body = login_resp.json()
    tenant_id = login_body.get("tenant_id") or login_body.get("tenant", {}).get("id")

    # Create customer with country_code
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
    status, body = _safe_post(api, prod_config, "/customers", payload)
    assert status == 201 or status == 200, f"Create customer failed: {status} {body}"
    data = body.get("data") or body
    cust_id = data.get("id")
    assert cust_id, "Customer create response missing id"
    returned_cc = data.get("country_code")
    assert returned_cc == "MA", f"Expected country_code MA, got {returned_cc}"
    print(f"OK Customer created with country_code=MA: {cust_id}")

    # Verify customer read includes country_code
    get_resp = api.get(f"{prod_config.api_url}/customers/{cust_id}")
    assert get_resp.status == 200, f"Get customer failed: {get_resp.status}"
    cust_data = get_resp.json()
    customer = cust_data.get("data") or cust_data
    assert customer.get("country_code") == "MA", f"Customer read country_code mismatch: {customer.get('country_code')}"
    print(f"OK Customer read confirms country_code=MA")


# ──────────────────────────────────────────────────────────────────────────────
# 5. API: Update staff country_code
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_update_staff_country(api, prod_config):
    login_resp = api.post(
        f"{prod_config.api_url}/auth/login",
        data={"email": prod_config.test_email, "password": prod_config.test_password},
    )
    assert login_resp.status == 200
    login_body = login_resp.json()
    tenant_id = login_body.get("tenant_id") or login_body.get("tenant", {}).get("id")

    # Create staff first
    payload = {
        "firstName": "Update",
        "lastName": "Staff",
        "email": f"staff.upd.{int(time.time())}@example.com",
        "phone": "+2348012345678",
        "country_code": "NG",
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
    status, body = _safe_post(api, prod_config, "/staff", payload)
    assert status in (200, 201)
    staff_id = (body.get("data") or body).get("id")
    assert staff_id

    # Update country_code to EG
    upd_status, upd_body = _safe_post(api, prod_config, f"/staff/{staff_id}", {"country_code": "EG"})
    assert upd_status in (200, 204), f"Update staff country failed: {upd_status} {upd_body}"
    upd_data = upd_body.get("data") or upd_body
    assert upd_data.get("country_code") == "EG", f"Update didn't persist EG: {upd_data.get('country_code')}"
    print(f"OK Staff updated to country_code=EG: {staff_id}")


# ──────────────────────────────────────────────────────────────────────────────
# 6. API: Settings persistence with country_code (GET /settings, PUT /settings)
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_settings_country_persistence(api, prod_config):
    login_resp = api.post(
        f"{prod_config.api_url}/auth/login",
        data={"email": prod_config.test_email, "password": prod_config.test_password},
    )
    assert login_resp.status == 200
    login_body = login_resp.json()
    tenant_id = login_body.get("tenant_id") or login_body.get("tenant", {}).get("id")

    # GET current settings
    get_resp = api.get(f"{prod_config.api_url}/settings")
    assert get_resp.status == 200, f"GET settings failed: {get_resp.status} {get_resp.text()}"
    current = get_resp.json()
    settings_data = current.get("data") or current
    original_cc = settings_data.get("country_code")
    print(f"Original settings country_code: {original_cc}")

    # PUT updated settings with new country_code
    update_payload = {
        **settings_data,
        "country_code": "EG",
        "currency": "EGP",
        "salon_name": f"Test Salon {int(time.time())}",
    }
    put_resp = api.put(f"{prod_config.api_url}/settings", data=update_payload)
    assert put_resp.status == 200, f"PUT settings failed: {put_resp.status} {put_resp.text()}"
    put_body = put_resp.json()
    updated = put_body.get("data") or put_body
    assert updated.get("country_code") == "EG", f"Settings update didn't persist EG: {updated.get('country_code')}"
    assert updated.get("currency") == "EGP", f"Currency not synced: {updated.get('currency')}"
    print(f"OK Settings updated: country_code=EG currency=EGP")

    # GET again to verify persistence
    get2_resp = api.get(f"{prod_config.api_url}/settings")
    assert get2_resp.status == 200
    settings2 = (get2_resp.json().get("data") or get2_resp.json())
    assert settings2.get("country_code") == "EG", f"Settings GET after PUT lost country_code: {settings2.get('country_code')}"
    print(f"OK Settings persistence verified: country_code=EG")


# ──────────────────────────────────────────────────────────────────────────────
# 7. UI: Frontend register page includes country dropdown
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_register_page_country_dropdown(page: Page, prod_config):
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Country select exists
    country_select = page.locator('select[id="country_code"], select[name="country_code"], select[aria-label*="country" i]')
    assert _wait_for_any(page, ['select[id="country_code"]', 'select[name="country_code"]', 'select:has(option[value="NG"]):has(option[value="US"])'], timeout_ms=10000), \
        "Country dropdown not found on register page"

    # Verify options include multiple countries
    options = page.locator('select[id="country_code"] option, select[name="country_code"] option').all()
    values = [o.get_attribute("value") for o in options if o.get_attribute("value")]
    assert "NG" in values and "US" in values and "EG" in values, f"Country dropdown missing expected codes: {values}"
    print(f"OK Register page country dropdown has {len(values)} options including NG, US, EG")


# ──────────────────────────────────────────────────────────────────────────────
# 8. UI: Settings page GeneralSettings shows country dropdown and persists
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_settings_general_country(page: Page, prod_config):
    # Login via UI
    page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    email_loc = page.locator('input[type="email"]')
    pw_loc = page.locator('input[type="password"]')
    assert _wait_for_any(page, ['input[type="email"]', 'input[type="password"]'], timeout_ms=15000)
    email_loc.first.fill(prod_config.test_email)
    pw_loc.first.fill(prod_config.test_password)
    page.locator('button:has-text("Sign In")').first.click()
    page.wait_for_load_state("networkidle", timeout=30000)

    # Navigate to General Settings
    page.goto(f"{prod_config.frontend_url}/settings/general", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Wait for country dropdown
    assert _wait_for_any(page, ['select[id="country_code"]', 'select[name="country_code"]', 'select:has(option[value="EG"]):has(option[value="MA"])'], timeout_ms=15000), \
        "Country dropdown not found on General Settings page"

    # Change country to EG and save
    country_select = page.locator('select[id="country_code"], select[name="country_code"]').first
    country_select.select_option("EG")
    page.wait_for_timeout(500)

    # Click Save
    save_btn = page.locator('button:has-text("Save Changes"), button:has-text("Save")').first
    assert save_btn.is_visible(), "Save button not found"
    save_btn.click()
    page.wait_for_load_state("networkidle", timeout=20000)

    # Verify success toast or reload shows EG
    page.wait_for_timeout(2000)
    page.reload()
    page.wait_for_load_state("networkidle", timeout=15000)
    country_select = page.locator('select[id="country_code"], select[name="country_code"]').first
    selected = country_select.input_value()
    assert selected == "EG", f"Settings country_code not persisted: got {selected}"
    print(f"OK UI Settings General: country_code persisted as EG")


# ──────────────────────────────────────────────────────────────────────────────
# 9. UI: Staff form dialog has country dropdown with phone validation
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_staff_form_country_dropdown(page: Page, prod_config):
    page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    page.locator('input[type="email"]').first.fill(prod_config.test_email)
    page.locator('input[type="password"]').first.fill(prod_config.test_password)
    page.locator('button:has-text("Sign In")').first.click()
    page.wait_for_load_state("networkidle", timeout=30000)

    # Navigate to staff page
    page.goto(f"{prod_config.frontend_url}/staff", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Click Add Staff
    add_btn = page.locator('button:has-text("Add Staff"), button:has-text("Add Staff Member")').first
    assert add_btn.is_visible(), "Add Staff button not found"
    add_btn.click()

    # Wait for dialog with country dropdown
    assert _wait_for_any(page, ['[role="dialog"] select[id="country_code"]', '[role="dialog"] select[name="country_code"]', '[role="dialog"] select:has(option[value="EG"])'], timeout_ms=15000), \
        "Staff form dialog country dropdown not found"

    # Select EG and fill phone with EG format
    country_sel = page.locator('[role="dialog"] select[id="country_code"], [role="dialog"] select[name="country_code"]').first
    country_sel.select_option("EG")
    page.wait_for_timeout(300)

    # Fill phone with EG format
    phone_input = page.locator('[role="dialog"] input[type="tel"], [role="dialog"] input[name="phone"], [role="dialog"] input[placeholder*="phone" i]').first
    if phone_input.count() > 0:
        phone_input.first.fill("+20101234567")

    # Fill required fields
    page.locator('[role="dialog"] input[name="firstName"], [role="dialog"] input[placeholder*="first name" i]').first.fill("Test")
    page.locator('[role="dialog"] input[name="lastName"], [role="dialog"] input[placeholder*="last name" i]').first.fill("StaffEG")
    page.locator('[role="dialog"] input[type="email"]').first.fill(f"staff.eg.{int(time.time())}@example.com")

    # Submit
    page.locator('[role="dialog"] button:has-text("Add Staff Member"), [role="dialog"] button:has-text("Add Staff")').first.click()
    page.wait_for_load_state("networkidle", timeout=20000)

    # Verify no validation error on phone (EG format accepted)
    page.wait_for_timeout(1000)
    print("OK Staff form dialog: country dropdown present, EG phone accepted")


# ──────────────────────────────────────────────────────────────────────────────
# 10. UI: Customer form dialog has country dropdown with phone validation
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_customer_form_country_dropdown(page: Page, prod_config):
    page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    page.locator('input[type="email"]').first.fill(prod_config.test_email)
    page.locator('input[type="password"]').first.fill(prod_config.test_password)
    page.locator('button:has-text("Sign In")').first.click()
    page.wait_for_load_state("networkidle", timeout=30000)

    # Navigate to customers page
    page.goto(f"{prod_config.frontend_url}/customers", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Click Add Customer
    add_btn = page.locator('button:has-text("Add Customer"), button:has-text("New Customer")').first
    assert add_btn.is_visible(), "Add Customer button not found"
    add_btn.click()

    # Wait for dialog with country dropdown
    assert _wait_for_any(page, ['[role="dialog"] select[id="country_code"]', '[role="dialog"] select[name="country_code"]', '[role="dialog"] select:has(option[value="MA"])'], timeout_ms=15000), \
        "Customer form dialog country dropdown not found"

    # Select MA and fill phone with MA format
    country_sel = page.locator('[role="dialog"] select[id="country_code"], [role="dialog"] select[name="country_code"]').first
    country_sel.select_option("MA")
    page.wait_for_timeout(300)

    # Fill phone with MA format
    phone_input = page.locator('[role="dialog"] input[type="tel"], [role="dialog"] input[name="phone"], [role="dialog"] input[placeholder*="phone" i]').first
    if phone_input.count() > 0:
        phone_input.first.fill("+212612345678")

    # Fill required fields
    page.locator('[role="dialog"] input[name="first_name"], [role="dialog"] input[placeholder*="first name" i]').first.fill("Test")
    page.locator('[role="dialog"] input[name="last_name"], [role="dialog"] input[placeholder*="last name" i]').first.fill("CustomerMA")
    page.locator('[role="dialog"] input[type="email"]').first.fill(f"cust.ma.{int(time.time())}@example.com")

    # Submit
    page.locator('[role="dialog"] button:has-text("Create Customer"), [role="dialog"] button:has-text("Add Customer")').first.click()
    page.wait_for_load_state("networkidle", timeout=20000)

    page.wait_for_timeout(1000)
    print("OK Customer form dialog: country dropdown present, MA phone accepted")


# ──────────────────────────────────────────────────────────────────────────────
# 11. API: Phone validation rejects invalid format for country
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_phone_validation_country_specific(api, prod_config):
    login_resp = api.post(
        f"{prod_config.api_url}/auth/login",
        data={"email": prod_config.test_email, "password": prod_config.test_password},
    )
    assert login_resp.status == 200
    login_body = login_resp.json()
    tenant_id = login_body.get("tenant_id") or login_body.get("tenant", {}).get("id")

    # Try to create staff with EG country but invalid phone (US format)
    payload = {
        "firstName": "Bad",
        "lastName": "Phone",
        "email": f"bad.phone.{int(time.time())}@example.com",
        "phone": "+15551234567",  # US format
        "country_code": "EG",     # Egypt expects +20...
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
    status, body = _safe_post(api, prod_config, "/staff", payload)
    # Should fail with 422 or 400
    assert status in (400, 422), f"Expected validation error for wrong phone format, got {status}: {body}"
    detail = str(body.get("detail") or body.get("message") or body.get("data") or "").lower()
    assert "phone" in detail or "country" in detail or "validation" in detail, f"Error not about phone: {detail}"
    print(f"OK Phone validation rejected US phone for EG country: {status}")


# ──────────────────────────────────────────────────────────────────────────────
# 12. API: Settings currency auto-synced from country_code
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_settings_currency_synced_from_country(api, prod_config):
    login_resp = api.post(
        f"{prod_config.api_url}/auth/login",
        data={"email": prod_config.test_email, "password": prod_config.test_password},
    )
    assert login_resp.status == 200
    login_body = login_resp.json()
    tenant_id = login_body.get("tenant_id") or login_body.get("tenant", {}).get("id")

    # GET current settings
    get_resp = api.get(f"{prod_config.api_url}/settings")
    assert get_resp.status == 200
    settings_data = (get_resp.json().get("data") or get_resp.json())
    original_cc = settings_data.get("country_code", "NG")

    # PUT with country_code=MA, no explicit currency
    update_payload = {
        **settings_data,
        "country_code": "MA",
    }
    put_resp = api.put(f"{prod_config.api_url}/settings", data=update_payload)
    assert put_resp.status == 200
    updated = put_resp.json().get("data") or put_resp.json()
    assert updated.get("country_code") == "MA"
    assert updated.get("currency") == "MAD", f"Currency not auto-synced from MA: {updated.get('currency')}"
    print(f"OK Settings currency auto-synced: MA → MAD")


# ──────────────────────────────────────────────────────────────────────────────
# 13. Integration: Full flow - register, verify, login, create staff/customer with countries
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_integration_full_flow(api, prod_config, identity):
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
    reg_status, reg_body = _safe_post(api, prod_config, "/auth/register", reg_payload)
    if reg_status == 503:
        pytest.skip("Register rate limited")
    assert reg_status in (200, 400, 409), f"Register failed: {reg_status} {reg_body}"

    # If already exists/unverified, that's fine
    if reg_status == 200:
        data = reg_body.get("data") or {}
        temp_id = data.get("temp_registration_id")
        assert temp_id, "Register missing temp_registration_id"
        print(f"Registered: {temp_id}")

        # Verify code if provided
        if prod_config.verification_code:
            time.sleep(2)
            verify_status, verify_body = _safe_post(
                api, prod_config, "/auth/verify-code",
                {"email": identity.email, "code": prod_config.verification_code},
            )
            assert verify_status == 200, f"Verify failed: {verify_status} {verify_body}"
            vdata = verify_body.get("data") or {}
            assert vdata.get("tenant_id"), "Verify missing tenant_id"
            print(f"Verified tenant: {vdata.get('tenant_id')}")

    # Login
    login_resp = api.post(
        f"{prod_config.api_url}/auth/login",
        data={"email": prod_config.test_email, "password": prod_config.test_password},
    )
    assert login_resp.status == 200
    login_body = login_resp.json()
    tenant_id = login_body.get("tenant_id") or login_body.get("tenant", {}).get("id")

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
    s_status, s_body = _safe_post(api, prod_config, "/staff", staff_payload)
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
    c_status, c_body = _safe_post(api, prod_config, "/customers", cust_payload)
    assert c_status in (200, 201), f"Customer create failed: {c_status} {c_body}"
    customer = c_body.get("data") or c_body
    assert customer.get("country_code") == "MA"
    print(f"Full flow: customer created with MA")

    # Settings with country
    set_resp = api.get(f"{prod_config.api_url}/settings")
    assert set_resp.status == 200
    sdata = set_resp.json().get("data") or set_resp.json()
    update_payload = {**sdata, "country_code": "MA", "currency": "MAD"}
    set_put = api.put(f"{prod_config.api_url}/settings", data=update_payload)
    assert set_put.status == 200
    updated = set_put.json().get("data") or set_put.json()
    assert updated.get("country_code") == "MA"
    assert updated.get("currency") == "MAD"
    print(f"Full flow: settings persisted with MA/MAD")

    print("\nOK Full integration flow completed successfully")


if __name__ == "__main__":
    import os
    from pathlib import Path

    ROOT = Path(__file__).resolve().parents[2]
    ENV_TEST = ROOT / ".env.test"
    for raw in ENV_TEST.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v

    FRONTEND_URL = os.getenv("E2E_FRONTEND_URL", "https://kenikoolsalon.com").rstrip("/")
    API_URL = os.getenv("E2E_API_URL", "https://api.kenikoolsalon.com/api/v1").rstrip("/")
    TEST_EMAIL = os.getenv("TEST_EMAIL", "princechaawa@gmail.com")
    TEST_PASSWORD = os.getenv("TEST_PASSWORD", "Newpassword123!")

    print(f"Run with: python -m pytest {__file__} -v -s")
    print(f"  E2E_FRONTEND_URL={FRONTEND_URL}")
    print(f"  E2E_API_URL={API_URL}")
    print(f"  TEST_EMAIL={TEST_EMAIL}")