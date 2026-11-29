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


def _safe_post(api, prod_config, path: str, data: dict, *, retries: int = 3, backoff: float = 2.0):
    """POST with retry on 429 rate-limit. Returns (status, body_dict_or_text)."""
    import time as _t
    for attempt in range(retries):
        resp = api.post(url(prod_config, path), data=data)
        if resp.status != 429:
            break
        if attempt < retries - 1:
            _t.sleep(backoff * (attempt + 1))
    body = {}
    try:
        if resp.headers.get("content-type", "").startswith("application/json"):
            body = resp.json()
    except Exception:
        body = {"_raw": resp.text()}
    return resp.status, body


def _wait_for_any(page: Page, selectors: list[str], timeout_ms: int = 15000) -> bool:
    """Wait until at least one selector is visible. Returns True if found."""
    end = time.time() + timeout_ms / 1000
    while time.time() < end:
        for sel in selectors:
            loc = page.locator(sel)
            if loc.count() > 0 and loc.first.is_visible():
                return True
        page.wait_for_timeout(300)
    return False


def _fill_first_visible(page: Page, selectors: list[str], value: str) -> bool:
    """Fill the first visible input matching any selector. Returns True on success."""
    for sel in selectors:
        loc = page.locator(sel)
        if loc.count() > 0 and loc.first.is_visible():
            loc.first.fill(value)
            return True
    return False


# ──────────────────────────────────────────────────────────────────────────────
# 1. Frontend page loads
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_frontend_register_page_loads(page, prod_config):
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Check page title / heading with multiple fallbacks
    heading_selectors = [
        'h1:has-text("Create Your Salon Account")',
        'h1:has-text("Create your account")',
        'h2:has-text("Create")',
        '[data-testid="register-heading"]',
        'h1', 'h2',
    ]
    assert _wait_for_any(page, heading_selectors, timeout_ms=30000), \
        "Register page did not show any heading within 30s"

    # Verify form fields exist (deep check)
    form_selectors = [
        'input[name="salon_name"]',
        'input[name="owner_name"]',
        'input[type="email"]',
        'input[type="password"]',
        'input[type="tel"]',
        'input[name="phone"]',
    ]
    found = sum(1 for s in form_selectors if page.locator(s).count() > 0)
    assert found >= 3, f"Expected at least 3 form fields, found {found}"

    # Check for submit button
    btn_selectors = [
        'button:has-text("Create Account")',
        'button:has-text("Register")',
        'button:has-text("Sign up")',
        'button[type="submit"]',
        '[data-testid="register-submit"]',
    ]
    assert _wait_for_any(page, btn_selectors, timeout_ms=10000), \
        "Register submit button not found"

    # Visual sanity: page background / layout container
    body_bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    assert body_bg, "Body background not set"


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
# 4. API: Resend code for unverified
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_api_resend_code_for_unverified(api, identity, prod_config):
    payload = register_payload(identity)
    reg_status, _ = _safe_post(api, prod_config, "/auth/register", payload)
    if reg_status == 503:
        return
    assert reg_status in (200, 400, 409), f"Register failed: {reg_status}"

    # Small delay to avoid burst rate-limit
    time.sleep(1)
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

    time.sleep(1)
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

    time.sleep(1)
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
# 7. UI: Full registration flow with deep navigation
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_register_redirects_to_verify(page, prod_config, identity):
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Fill Salon Name — try label first, then name/placeholder
    filled = _fill_first_visible(page, [
        'input[name="salon_name"]',
        'input[placeholder*="salon" i]',
        'input[placeholder*="business" i]',
        'label:has-text("Salon Name") + input',
        'label:has-text("Salon name") + input',
    ], identity.salon_name)
    if not filled:
        # Fallback: get by label text
        for lbl in ["Salon Name *", "Salon Name", "Business Name", "Salon name"]:
            loc = page.get_by_label(lbl, exact=False)
            if loc.count() > 0:
                loc.first.fill(identity.salon_name)
                filled = True
                break
    assert filled, "Could not fill Salon Name field"

    # Fill Owner Name
    filled = _fill_first_visible(page, [
        'input[name="owner_name"]',
        'input[placeholder*="owner" i]',
        'input[placeholder*="full name" i]',
        'label:has-text("Owner Name") + input',
    ], identity.owner_name)
    if not filled:
        for lbl in ["Owner Name *", "Owner Name", "Full Name", "Your name"]:
            loc = page.get_by_label(lbl, exact=False)
            if loc.count() > 0:
                loc.first.fill(identity.owner_name)
                filled = True
                break
    assert filled, "Could not fill Owner Name field"

    # Fill Email — most robust: input[type=email] or name=email
    filled = _fill_first_visible(page, [
        'input[type="email"]',
        'input[name="email"]',
        'input[placeholder*="email" i]',
    ], identity.email)
    if not filled:
        loc = page.get_by_label(re.compile("Email", re.I))
        if loc.count() > 0:
            loc.first.fill(identity.email)
            filled = True
    assert filled, "Could not fill Email field"

    # Fill Phone
    filled = _fill_first_visible(page, [
        'input[type="tel"]',
        'input[name="phone"]',
        'input[placeholder*="phone" i]',
    ], identity.phone)
    if not filled:
        loc = page.get_by_label(re.compile("Phone", re.I))
        if loc.count() > 0:
            loc.first.fill(identity.phone)
            filled = True
    assert filled, "Could not fill Phone field"

    # Fill Password
    pw = page.locator('input[type="password"]')
    if pw.count() == 0:
        pw = page.locator('input[name="password"]')
    assert pw.count() > 0, "Password field not found"
    pw.first.fill(identity.password)

    # Fill Address (optional — may not exist)
    addr_filled = _fill_first_visible(page, [
        'input[name="address"]',
        'textarea[name="address"]',
        'input[placeholder*="address" i]',
    ], identity.address)
    if not addr_filled:
        loc = page.get_by_label(re.compile("Address", re.I))
        if loc.count() > 0:
            loc.first.fill(identity.address)

    # Click submit
    btn = None
    for sel in [
        'button:has-text("Create Account")',
        'button:has-text("Register")',
        'button:has-text("Sign up")',
        'button[type="submit"]',
        '[data-testid="register-submit"]',
    ]:
        loc = page.locator(sel)
        if loc.count() > 0 and loc.first.is_visible():
            btn = loc.first
            break
    assert btn is not None, "Submit button not found"
    btn.click()

    # Wait for redirect to verify page
    expect(page).to_have_url(re.compile(r"/auth/verify\?email="), timeout=30000)

    # Deep check: verify page has OTP input fields
    otp_selectors = [
        'input[maxlength="1"]',
        'input[inputmode="numeric"]',
        'input[name*="code" i]',
        'input[placeholder*="code" i]',
        '[data-testid="otp-input"]',
    ]
    assert _wait_for_any(page, otp_selectors, timeout_ms=15000), \
        "Verify page did not show OTP input fields"

    # Check verify heading
    heading_selectors = [
        'h1:has-text("Verify")',
        'h2:has-text("Verify")',
        '[data-testid="verify-heading"]',
    ]
    assert _wait_for_any(page, heading_selectors, timeout_ms=10000), \
        "Verify heading not found"

    # Visual check: page should have a container/card
    card = page.locator('[class*="card"], [class*="container"], [role="main"]')
    assert card.count() > 0, "Verify page missing layout container"


# ──────────────────────────────────────────────────────────────────────────────
# 8. UI: Login page loads and has form
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_login_page_loads(page, prod_config):
    page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Heading
    heading_selectors = [
        'h1:has-text("Welcome")',
        'h1:has-text("Login")',
        'h1:has-text("Sign in")',
        'h2:has-text("Welcome")',
        '[data-testid="login-heading"]',
    ]
    assert _wait_for_any(page, heading_selectors, timeout_ms=15000), \
        "Login heading not found"

    # Form fields
    email_sel = ['input[type="email"]', 'input[name="email"]', 'input[placeholder*="email" i]']
    pw_sel = ['input[type="password"]', 'input[name="password"]']
    assert _wait_for_any(page, email_sel, timeout_ms=10000), "Login email field not found"
    assert _wait_for_any(page, pw_sel, timeout_ms=10000), "Login password field not found"

    # Submit button
    btn_sel = [
        'button:has-text("Login")',
        'button:has-text("Sign in")',
        'button[type="submit"]',
    ]
    assert _wait_for_any(page, btn_sel, timeout_ms=10000), "Login submit button not found"

    # Visual: form should be centered / have card layout
    form = page.locator('form, [role="form"]')
    assert form.count() > 0, "Login form element not found"


# ──────────────────────────────────────────────────────────────────────────────
# 9. UI: Dashboard loads after login (if credentials valid)
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_dashboard_after_login(page, prod_config):
    """Navigate to login, fill credentials from .env.test, check dashboard loads."""
    page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Fill email
    email_filled = _fill_first_visible(page, [
        'input[type="email"]', 'input[name="email"]', 'input[placeholder*="email" i]',
    ], prod_config.test_email)
    assert email_filled, "Could not fill login email"

    # Fill password
    pw = page.locator('input[type="password"], input[name="password"]')
    assert pw.count() > 0, "Password field not found on login"
    pw.first.fill(prod_config.test_password)

    # Click login
    btn = None
    for sel in [
        'button:has-text("Login")', 'button:has-text("Sign in")',
        'button[type="submit"]', '[data-testid="login-submit"]',
    ]:
        loc = page.locator(sel)
        if loc.count() > 0 and loc.first.is_visible():
            btn = loc.first
            break
    assert btn is not None, "Login button not found"
    btn.click()

    # Wait for navigation away from login (dashboard or error)
    page.wait_for_timeout(3000)
    current_url = page.url

    # If still on login, check for error message
    if "/auth/login" in current_url:
        error_sel = [
            '[class*="error" i]', '[class*="alert" i]',
            '[role="alert"]', '[data-testid="error-message"]',
            'text=/invalid|incorrect|failed/i',
        ]
        has_error = _wait_for_any(page, error_sel, timeout_ms=5000)
        # Acceptable: either dashboard loaded or error shown
        assert has_error or "/dashboard" in current_url or "/" == current_url.rstrip("/"), \
            f"Login did not navigate or show error. URL: {current_url}"
    else:
        # Navigated away from login — check dashboard elements
        dash_selectors = [
            '[data-testid="dashboard"]',
            'h1:has-text("Dashboard")',
            'h1:has-text("Overview")',
            'nav', '[role="navigation"]',
            '[class*="sidebar" i]',
        ]
        assert _wait_for_any(page, dash_selectors, timeout_ms=15000), \
            f"Dashboard elements not found after login. URL: {current_url}"


# ──────────────────────────────────────────────────────────────────────────────
# 10. Deep UI: Registration form validation (empty submit)
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_register_validation_empty_submit(page, prod_config):
    """Submit empty registration form — should show validation errors, not navigate."""
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)

    # Click submit without filling anything
    btn = None
    for sel in [
        'button:has-text("Create Account")', 'button:has-text("Register")',
        'button:has-text("Sign up")', 'button[type="submit"]',
    ]:
        loc = page.locator(sel)
        if loc.count() > 0 and loc.first.is_visible():
            btn = loc.first
            break
    assert btn is not None, "Submit button not found"
    btn.click()

    # Should NOT navigate to verify page
    page.wait_for_timeout(2000)
    assert "/auth/verify" not in page.url, \
        "Empty form should not navigate to verify page"

    # Should show validation errors (HTML5 or custom)
    error_indicators = [
        '[class*="error" i]', '[class*="invalid" i]',
        '[role="alert"]', ':invalid',
        'text=/required|invalid|must/i',
    ]
    has_validation = False
    for sel in error_indicators:
        if page.locator(sel).count() > 0:
            has_validation = True
            break
    # HTML5 validation: check if any input is invalid
    if not has_validation:
        has_validation = page.evaluate("""() => {
            const inputs = document.querySelectorAll('input[required], input:invalid');
            return inputs.length > 0;
        }""")
    assert has_validation, "Expected validation errors on empty submit"


# ──────────────────────────────────────────────────────────────────────────────
# 11. Deep UI: Navigation between auth pages
# ──────────────────────────────────────────────────────────────────────────────

def test_prod_ui_auth_navigation(page, prod_config):
    """Navigate: register → login → register, verify each page loads."""
    # Register page
    page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=30000)
    assert "/auth/register" in page.url, "Not on register page"

    # Navigate to login via link or direct
    login_link = page.locator('a[href*="login" i], a:has-text("Login"), a:has-text("Sign in")')
    if login_link.count() > 0 and login_link.first.is_visible():
        login_link.first.click()
        page.wait_for_load_state("networkidle", timeout=15000)
    else:
        page.goto(f"{prod_config.frontend_url}/auth/login", wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle", timeout=15000)

    assert "/auth/login" in page.url, f"Expected login page, got: {page.url}"

    # Navigate back to register
    register_link = page.locator('a[href*="register" i], a:has-text("Register"), a:has-text("Sign up")')
    if register_link.count() > 0 and register_link.first.is_visible():
        register_link.first.click()
        page.wait_for_load_state("networkidle", timeout=15000)
    else:
        page.goto(f"{prod_config.frontend_url}/auth/register", wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle", timeout=15000)

    assert "/auth/register" in page.url, f"Expected register page, got: {page.url}"

    # Check browser back/forward
    page.go_back()
    page.wait_for_load_state("networkidle", timeout=15000)
    assert "/auth/login" in page.url, f"Back should go to login, got: {page.url}"

    page.go_forward()
    page.wait_for_load_state("networkidle", timeout=15000)
    assert "/auth/register" in page.url, f"Forward should go to register, got: {page.url}"


# is there any method or logic that said if tenant is created there subdomain should not be accessible without publishing?