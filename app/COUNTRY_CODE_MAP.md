# Country Code (`country_code`) — Platform Usage & Opportunity Map

This document records every place `country_code` currently exists across the rebuild (`app/`) and what it should drive going forward.

---

## 1. Current state — where `country_code` is stored

### Backend (`app/server/app/`)

| File | Shape | Notes |
|------|-------|-------|
| `models/user.py:30` | `Mapped[str \| None] = mapped_column(String(3), nullable=True)` | Dedicated DB column on users |
| `models/staff.py:33` | `Mapped[str \| None] = mapped_column(String(3), nullable=True)` | Dedicated DB column on staff |
| `models/customer.py:41` | `Mapped[str \| None] = mapped_column(String(3), nullable=True)` | Dedicated DB column on customers |
| `models/temp_registration.py:32` | `Mapped[str \| None] = mapped_column(String(3), nullable=True)` | Dedicated DB column on temp registrations |
| `schemas/user.py` | — | Re-uses User model fields |
| `schemas/staff.py:30,50,75` | `country_code: str \| None` / `Optional[str]` | Create / Update / Read schemas |
| `schemas/customer.py:28,44,67` | `country_code: Optional[str]` | Create / Update / Read schemas |
| `schemas/registration.py:45,63-68` | `country_code: str = Field(default="NG", max_length=3)` | Registration schema with phone validator |
| `schemas/tenant_settings.py:100` | `country_code: str = Field(default="NG", max_length=3)` | Settings schema |
| `services/staff_service.py:145,168,205,227-228` | Writes `country_code` to User + Staff on create/update | |
| `services/registration_service.py:80,104,124,174,190` | Persists `country_code`; derives tenant currency on verify | |
| `services/tenant_settings_service.py:151-175` | `update_tenant_settings` writes `country_code` into `tenant.settings` JSONB | Stored in JSONB, **not** a dedicated column |
| `lib/constants.py:239-256` | `get_country_by_code`, `validate_phone` | Backend country lookup + phone validation |

### Frontend (`app/salon/src/`)

| File | Usage |
|------|-------|
| `lib/constants/countries.ts` | Source of truth: `COUNTRIES[]` with `code`, `dial_code`, `phone_regex`, `currency_code`, `currency_name`. Exports `getCountryByCode`, `getCountryByCurrency`, `validatePhone`, `normalisePhone`. |
| `pages/RegisterPage.tsx` | Country dropdown → phone placeholder derived from `dial_code`; phone validated against selected country; country re-validation on change. |
| `pages/settings/GeneralSettings.tsx:67` | Country dropdown updates `country_code` and auto-sets `currency` from `c.currency_code`. |
| `components/staff/StaffFormDialog.tsx` | Country dropdown; phone validated on submit against `form.country_code`. |
| `pages/customers/CustomerFormDialog.tsx` | Country dropdown; phone validated on submit against `form.country_code`. |
| `features/settings/types.ts:27` | `country_code?: string` |
| `features/settings/service.ts:9` | `DEFAULT_TENANT_SETTINGS.country_code = "NG"` |
| `features/settings/service.ts:69` | `normalizeTenantSettings` preserves `country_code` on load |
| `features/settings/api.ts:18` | `update: PUT /settings` |
| `features/settings/hooks.ts:34,47` | GET/PUT settings through `TenantSettingsData` |

---

## 2. Current behavior summary

| Concern | Implemented? | Notes |
|---------|--------------|-------|
| Capture on staff/customer/user registration | ✅ | Columns + schemas + service writes |
| Capture on tenant settings | ✅ | Stored in `tenant.settings` JSONB |
| Phone validation at input time | ✅ (registration/server + staff/customer/client) | Server-side validation on registration only |
| Country → currency auto-fill | ✅ (settings + register) | One-way; can be manually overridden after |
| Settings persistence round-trip | ✅ | `PUT /settings` → JSONB → `GET /settings` returns it |
| UI wide layout for forms | ✅ (done this session) | RegisterPage uses 2-col grid; AuthLayout widened |

---

## 3. What `country_code` should drive (opportunities)

### Priority 1 — correctness bugs (low effort)

**A. Lock currency to country (tenant settings)**
Today `country_code` and `currency` can drift (pick Egypt → currency manually set to USD). Make `country_code` authoritative: if `country_code=EG`, currency is `EGP`. Enforce in `update_tenant_settings` using `getCountryByCurrency` (already exists in `lib/constants/countries.ts` and `app/server/app/lib/constants.py`).

**B. Dynamic phone placeholder + server validation in Staff/Customer dialogs**
`RegisterPage` now uses `dial_code` as the phone placeholder and validates server-side. `StaffFormDialog` and `CustomerFormDialog` validate client-side but still use static placeholders and no server-side phone validation. Apply the same pattern to both.

**C. SMS gateway routing by country**
`operational_config.sms_provider` is global (Termii/Twilio/none). Per-recipient routing should be derived from `country_code` + `dial_code` (e.g. Termii for NG, Twilio for US/GB/CA). Enables correct sender ID and pricing per destination.

### Priority 2 — platform features (medium effort)

**D. Tax & invoice defaults by country**
Seed default `tax_rate` and invoice currency symbol from `country_code`. Invoices/receipts/PDFs (the build includes `jspdf` + `html2canvas`) should render the tenant's currency symbol instead of a hardcoded one.

**E. Timezone & locale defaults**
`timezone` is a separate dropdown that can contradict `country_code`. Derive default timezone from country (NG → Africa/Lagos, US → America/New_York, etc.) and format dates/numbers per locale.

**F. Compliance / consent text by country**
GDPR (EU), POPIA (ZA), NDPR (NG) require different consent copy and retention. `country_code` is the key for showing the correct legal footer / consent checkbox.

**G. Public booking page localization**
The public booking page should display the tenant's currency and phone format so customers see local pricing and dial instructions, not a generic default.

### Priority 3 — data modeling (requires migration)

**H. Dedicated `country_code` column on tenants**
Today tenant `country_code` lives in the `tenant.settings` JSONB. Anything that needs to query/filter by country (e.g. "list all NG tenants", analytics by country) needs a real `country_code` column on the `tenants` table + Alembic migration.

---

## 4. Recommended order

1. **Currency lock** (A) + **dynamic phone placeholders in staff/customer dialogs** (B) — correctness fixes, low risk.
2. **SMS routing by country** (C) — direct revenue/delivery impact.
3. **Tax/invoice defaults** (D) + **timezone/locale** (E) — user-facing polish.
4. **Compliance text** (F) + **public booking localization** (G).
5. **Dedicated tenant `country_code` column** (H) — only if querying/filtering by country is needed.

---

## 5. Auth Pages Consistency Audit

### 5.1 Pages audited
`RegisterPage.tsx`, `LoginPage.tsx`, `ForgotPasswordPage.tsx`, `ResetPasswordPage.tsx`, `VerifyEmailPage.tsx`, `MfaVerifyPage.tsx`, `ProfilePage.tsx`, `components/staff/StaffFormDialog.tsx`, `pages/customers/CustomerFormDialog.tsx`, `pages/settings/GeneralSettings.tsx`.

### 5.2 Consistent (shared utilities)
| Concern | Implementation | Pages |
|---------|---------------|-------|
| Email validation | `validateEmail` (`auth-validation.ts:19`) — `/^[^\s@]+@[^\s@]+\.[^\s@]+$/` | Register, Login, Forgot, Reset, Verify, Profile |
| Password validation | `validatePassword` / `PASSWORD_RULES` / `PasswordStrengthIndicator` | Register, Reset, Profile (change-password) |
| 6-digit code validation | `/^\d{6}$/` regex | VerifyEmail, ResetPassword, MfaVerify |
| API error messages | `getApiErrorMessage` (`auth-validation.ts:71`) | All pages |

### 5.3 Inconsistencies

#### (a) Two different `validatePhone` implementations
| Implementation | File | Behavior |
|----------------|------|----------|
| Static | `lib/utils/auth-validation.ts:23-26` | `/^\+?[0-9]{7,20}$/` — country-unaware |
| Country-aware | `lib/constants/countries.ts:165-180` | Per-country `phone_regex` + `dial_code` |

**Impact:** Any page importing from `auth-validation` accepts formats that fail country-specific validation (e.g. US `+1555...` passes the static regex but not Egypt's `+20...`).

#### (b) Phone placeholder inconsistency
| Page | Placeholder |
|------|-------------|
| **RegisterPage** | Dynamic: `${dial_code} 123 456 7890` (fixed this session) |
| **StaffFormDialog** | Static: `"+234 123 456 7890"` (Nigeria only) |
| **CustomerFormDialog** | Static: `"+234 123 456 7890"` (Nigeria only) |
| **GeneralSettings** | None (currency auto-set from country) |
| **Login / Forgot / Reset / MFA / Profile** | No phone field or static `tel` input |

#### (c) Country selection availability
| Page | Country Dropdown | Phone auto-set from country |
|------|-----------------|---------------------------|
| **RegisterPage** | ✅ | ✅ (dynamic placeholder + re-validation on change) |
| **GeneralSettings** | ✅ | ✅ (auto-sets `currency`) |
| **StaffFormDialog** | ✅ | ❌ (static placeholder, no auto-set) |
| **CustomerFormDialog** | ✅ | ❌ (static placeholder, no auto-set) |
| **Login / Forgot / Reset / MFA / Profile** | ❌ (no country selection) |

#### (d) Phone field availability
| Page | Phone field |
|------|-------------|
| RegisterPage | ✅ (full form) |
| Login / Forgot / Reset / MFA | ❌ (no phone field) |
| Profile | ✅ (`tel` input, static, no country awareness) |
| Staff / Customer dialogs | ✅ (country dropdown, placeholder not dynamic) |

#### (e) Server-side phone validation
Only registration validates phone against country server-side (`schemas/registration.py`, `services/registration_service.py`). Staff/customer create/update do **not** re-validate phone against `country_code` on the server.

### 5.4 Bottom line
The auth pages are **not fully consistent** on phone handling. Email/password/code validation is shared, but phone handling diverges: a static country-unaware validator plus a static `+234` placeholder coexists with a country-aware validator and dynamic placeholders. Country selection exists on Register + Settings but is not wired identically to the phone input in Staff/Customer dialogs.

**Recommended immediate fixes:**
1. Unify `validatePhone` to the country-aware implementation (`countries.ts`), accepting `country_code`.
2. Apply the dynamic `dial_code` placeholder to `StaffFormDialog`, `CustomerFormDialog`, and `Profile`.
3. Wire country selection → phone placeholder/validation re-run in Staff/Customer dialogs to match `RegisterPage`.
4. Add server-side phone-vs-country validation on staff/customer create/update.
5. Add country dropdown to Profile phone field.

## 6. Files to touch per item

| Item | Backend files | Frontend files |
|------|---------------|----------------|
| A Currency lock | `services/tenant_settings_service.py`, `schemas/tenant_settings.py` | `pages/settings/GeneralSettings.tsx` |
| B Phone placeholders | `services/staff_service.py`, `services/customer_service.py` | `components/staff/StaffFormDialog.tsx`, `pages/customers/CustomerFormDialog.tsx` |
| C SMS routing | `services/` (sms/paystack/notification), `lib/constants.py` | Notification/SMS hooks |
| D Tax/invoice | `services/`, invoice/PDF generators | Invoice/receipt components |
| E Timezone/locale | `lib/constants.py` | Date/time formatting utilities |
| F Compliance | Legal/consent copy | Settings/auth forms |
| G Public booking | Public API routes | `pages/public/PublicBookingPage.tsx` |
| H Tenant column | Alembic migration, `models/tenant.py` | — |

---

**Bottom line:** `country_code` is captured end-to-end but only *acted on* for phone validation and one-way currency fill. The immediate wins are locking currency to country and applying the dynamic phone placeholder/validation pattern to the Staff and Customer dialogs.

---

## 7. State Management & Constants — Consistency Investigation

### 7.1 Zustand Stores — three independent patterns, no shared base

| Store | File | State Shape | Actions | Persistence |
|-------|------|-------------|---------|-------------|
| **Auth** | `features/auth/store.ts:18` | `user`, `tenant`, `isAuthenticated`, `initialized` | `setSession`, `clearSession`, `setInitialized`, `reset` | ❌ none |
| **Settings** | `features/settings/store.ts:10` | `settings` (`TenantSettingsData`) | `setSettings` (normalizes via `normalizeTenantSettings`) | ❌ none |
| **Notifications** | `features/notifications/store.ts:72` | `items[]`, `unreadCount`, `total`, pagination, `filters`, `loading*`, `connected`, `error` | `push`, `load`, `loadMore`, `getById`, `setFilters`, `markRead`, `markAllRead`, `connectRealtime`, `disconnectRealtime` | ❌ none |

**Inconsistencies:**
- No shared `createStore` helper — each calls `create()` directly with no wrapper for `persist` middleware, devtools naming, or selector memoization.
- No persistence: none survive page refresh (no `persist` + `createJSONStorage`).
- Different `loading`/`error` conventions: auth has `initialized`, settings has none, notifications has `loading`/`loadingMore`/`error`.
- Notifications uses module-level `listenersBound` (`store.ts:59`) — mutable global outside Zustand, not tracked by devtools.
- No async action error-handling pattern shared across stores.

### 7.2 Constants — duplicated and scattered

| File | Contents | Issues |
|------|----------|--------|
| `lib/constants.ts` | `ACCESS_TOKEN_COOKIE`, `REFRESH_TOKEN_COOKIE`, `API_BASE`, `USER_STATUS_*`, `ROLE_*`, `APPOINTMENT_STATUS_*`, `PASSWORD_MIN_LENGTH = 8` | `PASSWORD_MIN_LENGTH` duplicated |
| `lib/constants/countries.ts` | `CountryConfig`, `COUNTRIES[15]`, `CURRENCY_TO_COUNTRY`, `getCountryByCode`, `getCountryByCurrency`, `validatePhone` (country-aware), `normalisePhone` | Source of truth for countries |
| `lib/utils/auth-validation.ts` | `PASSWORD_RULES.minLength = 8`, `validateEmail`, `validatePhone` (static `/^\+?[0-9]{7,20}$/`), `normalizePhone`, `calculatePasswordStrength`, `validatePassword`, `getApiErrorMessage` | `PASSWORD_MIN_LENGTH` dup, `validatePhone` dup (static vs country-aware), `normalizePhone` dup |
| `lib/utils/format.ts` | `formatCurrency`, `formatDate`, `formatTime` | `formatDate`/`formatTime` duplicated in `date.ts` |
| `lib/utils/date.ts` | `formatDate`, `formatTime` | Exact duplicates of `format.ts` |

**Duplications:**
1. `PASSWORD_MIN_LENGTH = 8` in `constants.ts:20` and `auth-validation.ts:12` (`PASSWORD_RULES.minLength`).
2. `validatePhone`: static country-unaware in `auth-validation.ts:23-26` vs country-aware in `countries.ts:165-180`. Pages importing the static one accept formats that fail per-country validation.
3. `normalizePhone` / `normalisePhone` same logic, different spelling in `auth-validation.ts:28` and `countries.ts:160`.
4. `formatDate` / `formatTime` identical bodies in both `format.ts` and `date.ts`.

**Folder structure:** Arbitrary split — flat `lib/constants.ts` + nested `lib/constants/countries.ts`; `lib/utils/` mixes auth-validation/format/date with no domain grouping.

### 7.3 Immediate fixes needed for consistency

| Area | Fix |
|------|-----|
| **Stores** | Create `lib/stores/createStore.ts` wrapper with `persist` middleware, devtools name, selector memoization (`shallow` equality). Refactor auth/settings/notifications to use it. Add `loading`/`error` base fields. Move `listenersBound` inside notifications store. |
| **Constants** | Consolidate into domain files: `lib/constants/auth.ts` (password/email/phone), `lib/constants/app.ts` (roles, statuses, appointment statuses, cookies), `lib/constants/countries.ts` (countries + phone/currency helpers). Single `PASSWORD_MIN_LENGTH`. Deprecate static `validatePhone` in `auth-validation.ts`; route all callers to `countries.ts` version. Merge `format.ts`/`date.ts` into one `lib/utils/format.ts`. |
| **Validation** | Replace all `validatePhone` imports from `auth-validation.ts` with `countries.ts` version; update call sites to pass `country_code`. |

---

**Bottom line:** The frontend state and constants layer is **not consistent or organized**. Three Zustand stores with zero shared infrastructure, duplicated constants across 5 files, and two competing phone validators. The fixes above are prerequisites for reliable `country_code` propagation and any further feature work.
