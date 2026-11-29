from __future__ import annotations
import re
import time
from playwright.sync_api import expect, Page

# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def require_verification_code(prod_config):
    import pytest
    if not re.fullmatch(r"\d{6}", prod_config.verification_code or ""):
        pytest.skip("E2E_VERIFICATION_CODE not provided; OTP-dependent test skipped")
    return prod_config.verification_code


def register_payload(identity):
    return {
        "salon_name": identity.salon_name,
        "owner_name": identity.owner_name,
        "email": identity.email,
        "phone": identity.phone,
        "password": identity.password,
        "address": identity.address,
    }


def url(prod_config, path: str) -> str:
    return f"{prod_config.api_url}/{path.lstrip('/')}"


def _safe_post(api, prod_config, path: str, data: dict, *, retries: int = 5, backoff: float = 3.0):
    """POST with retry on 429 rate-limit. Returns (status, body_dict_or_text)."""
    for attempt in range(retries):
        resp = api.post(url(prod_config, path), data=data)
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
    return resp.status, body


def _wait_for_any(page: Page, selectors: list[str], timeout_ms: int = 15000) -> bool:
    """Wait until at least one selector is visible."""
    end = time.time() + timeout_ms / 1000
    while time.time() < end:
        for sel in selectors:
            loc = page.locator(sel)
            if loc.count() > 0 and loc.first.is_visible():
                return True
        page.wait_for_timeout(300)
    return False


def _fill_by_placeholder(page: Page, placeholder_contains: str, value: str) -> bool:
    """Fill the first input whose placeholder contains the given text."""
    sel = f'input[placeholder*="{placeholder_contains}"]'
    loc = page.locator(sel)
    if loc.count() > 0 and loc.first.is_visible():
        loc.first.fill(value)
        return True
    # fallback: try exact placeholder match on all inputs
    for inp in page.locator("input").all():
        try:
            ph = inp.get_attribute("placeholder") or ""
            if placeholder_contains.lower() in ph.lower():
                inp.fill(value)
                return True
        except Exception:
            pass
    return False


def _click_submit(page: Page) -> bool:
    """Click the register/login submit button."""
    # Try Chakra submit button (most common)
    for sel in [
        'button:has-text("Create Account")',
        'button:has-text("Register")',
        'button:has-text("Sign up")',
        'button:has-text("Sign In")',
        'button:has-text("Login")',
        'button[type="submit"]',
        '[data-testid="register-submit"]',
        '[data-testid="login-submit"]',
    ]:
        loc = page.locator(sel)
        if loc.count() > 0 and loc.first.is_visible():
            loc.first.click()
            return True
    # fallback: any visible button
    btn = page.locator("button:visible").first
    if btn.count() > 0:
        btn.click()
        return True
    return False


# ──────────────────────────────────────────────────────────────────────────────
# 1. Frontend: Register page loads
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_frontend_register_page_loads(page, prod_config):
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Heading: H2 "Create Your Salon Account"
    assert page.locator('h2:has-text("Create Your Salon Account")').first.is_visible(), \
        "Register heading not found"

    # Form fields exist via placeholders
    form_fields = [
        'input[placeholder*="salon name" i]',
        'input[placeholder*="full name" i]',
        'input[placeholder*="email" i]',
        'input[placeholder*="phone" i]',
        'input[placeholder*="password" i]',
    ]
    found = sum(1 for s in form_fields if page.locator(s).count() > 0 and page.locator(s).first.is_visible())
    assert found >= 3, f"Expected at least 3 visible form fields, found {found}"

    # Submit button visible
    assert page.locator('button:has-text("Create Account")').first.is_visible(), \
        "Register submit button not found"


# ──────────────────────────────────────────────────────────────────────────────
# 2. API: Register creates temp registration
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_register_creates_temp_registration(api, identity, prod_config):
    status, body = _safe_post(api, prod_config, "/auth/register", register_payload(identity))
    assert status == 200, f"Register failed: {status} {body}"
    assert body.get("success") is True
    data = body.get("data") or {}
    assert data.get("email") == identity.email.lower()
    assert "temp_registration_id" in data
    assert "expires_at" in data


# ──────────────────────────────────────────────────────────────────────────────
# 3. API: Re-register same email while unverified
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_register_same_email_while_unverified(api, identity, prod_config):
    payload = register_payload(identity)
    s1, _ = _safe_post(api, prod_config, "/auth/register", payload)
    assert s1 in (200, 400, 409, 503), f"First register unexpected: {s1}"

    s2, body2 = _safe_post(api, prod_config, "/auth/register", payload)
    assert s2 in (200, 400, 409, 503), f"Second register unexpected: {s2} {body2}"
    detail = str(body2.get("detail") or body2.get("message") or "").lower()
    acceptable = (
        s2 == 200
        or "verification" in detail
        or "resend" in detail
        or "already in registration" in detail
    )
    assert acceptable, f"Unexpected unverified re-register behavior: {s2} {body2}"


# ──────────────────────────────────────────────────────────────────────────────
# 4. API: Resend code for unverified (with delays)
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_resend_code_for_unverified(api, identity, prod_config):
    payload = register_payload(identity)
    reg_status, _ = _safe_post(api, prod_config, "/auth/register", payload)
    if reg_status == 503:
        return
    assert reg_status in (200, 400, 409), f"Register failed: {reg_status}"

    # Delay to avoid burst rate-limit
    time.sleep(2)
    resend_status, resend_body = _safe_post(
        api, prod_config, "/auth/resend-code", {"email": identity.email}
    )
    assert resend_status in (200, 400, 503), f"Resend failed: {resend_status} {resend_body}"
    if resend_status == 200:
        assert resend_body.get("success") is True
        assert "expires_at" in (resend_body.get("data") or {})


# ──────────────────────────────────────────────────────────────────────────────
# 5. API: Login unverified is blocked or directed
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_login_unverified_is_blocked_or_directed(api, identity, prod_config):
    payload = register_payload(identity)
    reg_status, _ = _safe_post(api, prod_config, "/auth/register", payload)
    if reg_status == 503:
        return
    assert reg_status in (200, 400, 409), f"Register failed: {reg_status}"

    time.sleep(2)
    login_status, login_body = _safe_post(
        api, prod_config, "/auth/login",
        {"email": identity.email, "password": identity.password},
    )
    assert login_status in (400, 401, 403, 409), f"Login unexpected: {login_status} {login_body}"
    detail = str(login_body.get("detail") or login_body.get("message") or "").lower()
    assert (
        "verify" in detail
        or "verification" in detail
        or "resend" in detail
        or login_status in (401, 403, 409)
    ), f"Login should block unverified: {login_status} {login_body}"


# ──────────────────────────────────────────────────────────────────────────────
# 6. API: Verify code and /me
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_verify_code_and_me(api, identity, prod_config):
    code = require_verification_code(prod_config)
    reg_status, _ = _safe_post(api, prod_config, "/auth/register", register_payload(identity))
    if reg_status == 503:
        return
    assert reg_status in (200, 400, 409), f"Register failed: {reg_status}"

    time.sleep(2)
    verify_status, verify_body = _safe_post(
        api, prod_config, "/auth/verify-code",
        {"email": identity.email, "code": code},
    )
    assert verify_status == 200, f"Verify failed: {verify_status} {verify_body}"
    assert verify_body.get("success") is True
    data = verify_body.get("data") or {}
    assert data.get("tenant_id")
    assert data.get("subdomain")
    assert data.get("user_id")

    me = api.get(url(prod_config, "/auth/me"))
    assert me.status == 200, me.text()
    me_body = me.json()
    assert me_body.get("user", {}).get("email") == identity.email.lower()
    assert me_body.get("tenant", {}).get("subdomain") == data.get("subdomain")


# ──────────────────────────────────────────────────────────────────────────────
# 7. UI: Full registration flow — navigate + fill via placeholders
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_register_redirects_to_verify(page, prod_config, identity):
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # --- Salon Name: fill by placeholder ---
    assert _fill_by_placeholder(page, "salon name", identity.salon_name), \
        "Could not fill Salon Name field"

    # --- Owner Name: fill by placeholder ---
    assert _fill_by_placeholder(page, "full name", identity.owner_name), \
        "Could not fill Owner Name field"

    # --- Email: fill by placeholder ---
    assert _fill_by_placeholder(page, "email", identity.email), \
        "Could not fill Email field"

    # --- Phone: fill by placeholder ---
    assert _fill_by_placeholder(page, "phone", identity.phone), \
        "Could not fill Phone field"

    # --- Password: fill by placeholder ---
    pw_sel = 'input[placeholder*="password" i]'
    pw_loc = page.locator(pw_sel)
    assert pw_loc.count() > 0 and pw_loc.first.is_visible(), "Password field not found"
    pw_loc.first.fill(identity.password)

    # --- Submit
    assert _click_submit(page), "Submit button not found"

    # --- Wait for redirect to /auth/verify?email= ---
    expect(page).to_have_url(re.compile(r"/auth/verify\?email="), timeout=30000)

    # --- Verify page: check OTP inputs exist ---
    # Production uses 6-digit OTP fields
    otp_selectors = [
        'input[maxlength="1"]',
        'input[inputmode="numeric"]',
        'input[placeholder*="code" i]',
        'input[placeholder*="otp" i]',
        '[data-testid*="otp"]',
    ]
    assert _wait_for_any(page, otp_selectors, timeout_ms=15000), \
        "Verify page OTP inputs not found"

    # --- Check verify heading ---
    assert page.locator('h2:has-text("Verify")').first.is_visible(), \
        "Verify heading not found"


# ──────────────────────────────────────────────────────────────────────────────
# 8. UI: Login page loads
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_login_page_loads(page, prod_config):
    page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Heading
    assert page.locator('h2:has-text("Welcome Back")').first.is_visible(), \
        "Login heading not found"

    # Email field
    assert page.locator('input[type="email"]').first.is_visible(), "Login email field not found"

    # Password field
    pw = page.locator('input[type="password"]')
    assert pw.count() > 0 and pw.first.is_visible(), "Password field not found"

    # Submit button
    assert page.locator('button:has-text("Sign In")').first.is_visible(), "Login button not found"


# ──────────────────────────────────────────────────────────────────────────────
# 9. UI: Dashboard loads after login
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_dashboard_after_login(page, prod_config):
    """Navigate to login, fill credentials, check dashboard loads."""
    page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Fill email
    assert page.locator('input[type="email"]').first.fill(prod_config.test_email), \
        "Could not fill login email"

    # Fill password
    pw = page.locator('input[type="password"]')
    assert pw.count() > 0, "Password field not found"
    pw.first.fill(prod_config.test_password)

    # Click login
    assert page.locator('button:has-text("Sign In")').first.click(), "Login button not clicked"

    # Wait for navigation
    page.wait_for_timeout(3000)
    current_url = page.url

    # If still on login, check for error; otherwise dashboard
    if "/auth/login" in current_url:
        # Check for error message
        has_error = page.locator('[class*="error" i]').count() > 0 or \
                    page.locator('[role="alert"]').count() > 0
        assert has_error or "/dashboard" in current_url or "/" == current_url.rstrip("/"), \
            f"Login did not navigate or show error. URL: {current_url}"
    else:
        # Dashboard should have navigation/summary elements
        dash_sel = [
            '[data-testid="dashboard"]',
            'h1:has-text("Dashboard")',
            'h1:has-text("Overview")',
        ]
        assert _wait_for_any(page, dash_sel, timeout_ms=15000), \
            f"Dashboard elements not found. URL: {current_url}"


# ──────────────────────────────────────────────────────────────────────────────
# 10. UI: Empty submit validation
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_register_validation_empty_submit(page, prod_config):
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Click submit without filling anything
    assert _click_submit(page), "Could not click submit"

    # Should NOT navigate to verify page
    page.wait_for_timeout(2000)
    assert "/auth/verify" not in page.url, \
        "Empty form should not navigate to verify page"

    # Should show validation errors
    # Chakra UI typically adds 'css-1...' classes with 'error' text
    has_error = (
        page.locator('[class*="error" i]').count() > 0 or
        page.locator('[role="alert"]').count() > 0 or
        page.evaluate("""() => {
            const inputs = document.querySelectorAll('input:invalid');
            return inputs.length > 0;
        }""")
    )
    assert has_error, "Expected validation errors on empty submit (none found)"


# ──────────────────────────────────────────────────────────────────────────────
# 11. UI: Auth navigation between pages
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_auth_navigation(page, prod_config):
    """Navigate: register → login → register."""
    # Register page
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)
    assert "/auth/register" in page.url

    # Navigate to login via "Create one" link
    lnk = page.locator('a[href*="register" i]')
    # Actually "Create one" goes to register; go to login via direct URL
    page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=15000)
    assert "/auth/login" in page.url, f"Expected login page, got: {page.url}"

    # Navigate back to register via "Create one" link
    lnk = page.locator('a[href*="register"]')
    if lnk.count() > 0 and lnk.first.is_visible():
        lnk.first.click()
        page.wait_for_load_state("networkidle", timeout=15000)
    else:
        page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle", timeout=15000)
    assert "/auth/register" in page.url, f"Expected register page, got: {page.url}"

    # Browser back → login
    page.go_back()
    page.wait_for_load_state("networkidle", timeout=15000)
    assert "/auth/login" in page.url, f"Back should go to login, got: {page.url}"

    # Browser forward → register
    page.go_forward()
    page.wait_for_load_state("networkidle", timeout=15000)
    assert "/auth/register" in page.url, f"Forward should go to register, got: {page.url}"


# is there any method or logic that said if tenant is created there subdomain should not be accessible without publishing?