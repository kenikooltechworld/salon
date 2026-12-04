# Subscription System Implementation Spec

## 1. PRICING PLANS — Complete Feature Matrix

| Feature | Free | Starter (₦10k) | Growth (₦20k) | Professional (₦35k) | Business (₦65k) | Enterprise (₦120k) |
|---------|------|----------------|---------------|---------------------|-----------------|-------------------|
| **Staff Members** | 1 | 3 | 5 | 10 | 25 | 50 |
| **Locations** | 1 | 1 | 1 | 1 | 2 | 3 |
| **Bookings/Month** | Unlimited | Unlimited | Unlimited | Unlimited | Unlimited | Unlimited |
| **Clients** | 100 | 500 | 1,000 | 2,000 | Unlimited | Unlimited |
| **SMS/Month** | 0 | 100 | 300 | 500 | 2,000 | 5,000 |
| **Trial Days** | N/A | 15 | 15 | 15 | 15 | 15 |

### Core Booking & Scheduling (All Tiers)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Online Booking Page | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Calendar & Scheduling | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Guest Booking | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Recurring Appointments | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Waitlist | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Rescheduling & Cancellation | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Slot Reservation (10-min) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Capacity Limits | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Public Booking Endpoints | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

### Client Management (All Tiers)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Client CRM & Profiles | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Service History & Preferences | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Customer Self-Service Portal | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Birthday/Anniversary Promotions | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Referral Program Tracking | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ |
| Customer Segmentation & Targeting | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Customer Lifetime Value Tracking | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Predictive Segmentation (AI) | ❌ | ❌ | ❌ | ❌ | ❌ | Coming |

### Point of Sale — Tier 1+ (Starter+)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| POS Transactions | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| POS Carts & Discounts | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| POS Receipts | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| POS Refunds | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| POS Commissions | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| POS Reports | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Offline POS Mode | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Inventory Deduction on Sale | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Low-Stock Alerts | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Quick Checkout & Split Payments | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |

### Staff Management (All Tiers)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Staff Profiles | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Shift Scheduling | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Shift Conflict Detection | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Time-off Requests | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Time Tracking | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Staff Reviews & Feedback | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Skill/Specialty Tracking | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Staff Dashboard | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

### Inventory Management — Tier 3+ (Professional+)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Product/Supply Tracking | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Stock Level Management | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Supplier Management | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Inventory Reconciliation | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Inventory Turnover Analysis | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Location-Specific Inventory | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |

### Locations & Resources — Tier 4+ (Business+)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Multi-Location Management | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| Location-Specific Configuration | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| Consolidated Reporting | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| Resource Management (Rooms, Chairs, Equipment) | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| Resource Availability Scheduling | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |

### Payments & Billing — Tier 1+ (Starter+)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Invoice Generation | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Invoice Templates (Custom Logo/Colors) | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| PDF Export & Email Delivery | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Invoice Status Tracking | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Payment Processing (Paystack) | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Payment Retry (up to 3x) | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Refund Processing | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Customer Balance Tracking | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Deposit Management | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Tax Calculation & Reporting | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Expense Tracking | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Financial Reconciliation | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Revenue Analytics | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |

### Notifications & Marketing — Tier 1+ (Starter+)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Email (Resend) Notifications | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| SMS (Termii) Notifications | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Appointment Confirmations & Reminders | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Customizable Notification Templates | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Notification Preferences & Opt-out | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Automated Marketing Campaigns | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Campaign Performance Tracking | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| A/B Testing | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Gift Cards | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Social Media Integration (Facebook, Instagram) | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Review Management | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |

### Memberships & Packages — Tier 2+ (Professional+)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Membership Management | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Service Packages | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Service Add-ons | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Group Bookings | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |

### Reporting & Analytics — Tier 2+ (Professional+)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Basic Analytics | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Financial Reports | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Advanced Reports | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| POS Reports | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Owner Dashboard | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Performance Metrics & KPIs | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Staff Productivity Metrics | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| No-Show Analytics | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Waitlist Analytics | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| White-Label Analytics | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |

### Integrations — Tier 2+ (Professional+)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Calendar Sync (Google, Outlook) | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Accounting (QuickBooks, Xero) | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Email Providers (SendGrid, Mailgun) | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Social Media Platforms | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| SMS Providers (Twilio) | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Payment Gateways (Stripe, Square, PayPal) | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |

### AI & Machine Learning — Coming Later (After Legacy Features Complete)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| AI-Powered Recommendations | ❌ | ❌ | ❌ | Coming | Coming | Coming |
| Predictive No-Show Forecasting | ❌ | ❌ | ❌ | Coming | Coming | Coming |
| Dynamic Pricing Based on Demand | ❌ | ❌ | ❌ | Coming | Coming | Coming |
| AI Chatbot for Customer Support | ❌ | ❌ | ❌ | Coming | Coming | Coming |
| Sentiment Analysis | ❌ | ❌ | ❌ | Coming | Coming | Coming |
| Churn Prediction | ❌ | ❌ | ❌ | Coming | Coming | Coming |

### White-Label — Tier 5+ (Enterprise+)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Custom Logo & Colors | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| Custom Domain | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| Email & Report Branding | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| Favicon Customization | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| Help Text Customization | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |

### Video & Media
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Video Consultations (Zoom/Meet/Teams) | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Session Recording (with Consent) | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Media Uploads (Cloudinary) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

### Compliance & Security (All Tiers)
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| HIPAA/GDPR Compliance | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Data Backup & Disaster Recovery | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Two-Factor Authentication | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Permission Management (RBAC) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Audit Logs | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Data Encryption at Rest | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

### Support Level
| Feature | Free | Starter | Growth | Professional | Business | Enterprise |
|---------|------|---------|--------|--------------|----------|------------|
| Email Support | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Priority Support | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Dedicated Account Manager | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| 24/7 Priority Support | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |

---

## 2. BACKEND API ROUTES — Complete Spec

Billing and subscription data is owned by the `PricingPlan` and `Subscription` records, not salon settings. Plan listing is public; subscription details and mutations require an owner/admin session.

### 2.1 GET `/api/v1/billing/plans`

Returns active plans, prices, feature data, and available billing cycles.

### 2.2 GET `/api/v1/billing/subscription`

Returns the current subscription with its plan, status, cycle, dates, payment summary, and any pending checkout.

### 2.3 POST `/api/v1/billing/subscribe`

**Request:** `{ "pricing_plan_id": "uuid", "billing_cycle": "monthly|yearly" }`

**Response:** `{ "data": { "authorization_url": "...", "reference": "...", "plan_code": "..." } }`

Payment confirmation and subscription activation are handled by Paystack webhooks, not by the browser return.

### 2.4 POST `/api/v1/billing/cancel`

**Request:** `{ "immediate": false }`

Scheduled cancellation disables renewal and preserves access through the current period.

### 2.5 POST `/api/v1/billing/change-cycle`

**Request:** `{ "billing_cycle": "monthly|yearly", "pricing_plan_id": "uuid" }`

Returns a Paystack checkout URL. The current subscription changes only after webhook confirmation.

---

## 3. PAYSTACK WEBHOOK — Complete Spec

**Endpoint:** `POST /api/v1/webhooks/paystack`
- Verify HMAC-SHA512 signature
- Respond 200 within 5s (async process)

| Event | Action |
|-------|--------|
| `subscription.create` | Upsert the tenant's subscription, activate the selected plan, and store Paystack identifiers |
| `invoice.create` | Accept the event for future upcoming-charge notifications |
| `invoice.payment_failed` | Set `status=past_due`, record the failed invoice, and increment the failure count once |
| `invoice.update` (success) | Set `status=active`, update dates, and extend the period once per invoice |
| `subscription.not_renew` | Set `subscription_status=non_renewing`; keep access until period end |
| `subscription.disable` | Mark the subscription cancelled; the expiry job downgrades the tenant after access ends |

Subscription webhook events are processed independently from booking `Payment` records.

---

## 4. SUBSCRIPTION STATE MACHINE

```
TRIAL ──► ACTIVE ──► PAST_DUE ──► ACTIVE ──► NON_RENEWING ──► CANCELLED ──► (Free)
   │          │              │              │
   │ trial_end│   invoice.    │   invoice.   │
   │ expire   │   payment_    │   payment_   │
   │          │   failed      │   succeeded  │
   │          │              │              │
   │          ▼              │              ▼
   │       ACTIVE         │              (continue)
   │                      │
   ▼                      ▼
  FREE               (dunning loop)
```

**Tenant Tier Mapping:**
- `trialing` / `active` / `past_due` / `non_renewing` → plan features
- `cancelled` / `expired` / `completed` → Free tier

---

## 5. FEATURE GATING (from legacy feature_flags.py)

| Feature | Path Prefix | Required Tier Level | Required Tier Name |
|---------|-------------|---------------------|-------------------|
| POS | `/api/v1/pos` | 1 | Starter |
| POS transactions | `/api/v1/pos/transactions` | 1 | Starter |
| POS carts | `/api/v1/pos/carts` | 1 | Starter |
| POS discounts | `/api/v1/pos/discounts` | 1 | Starter |
| POS receipts | `/api/v1/pos/receipts` | 1 | Starter |
| POS refunds | `/api/v1/pos/refunds` | 1 | Starter |
| POS commissions | `/api/v1/pos/commissions` | 1 | Starter |
| POS reports | `/api/v1/pos/reports` | 1 | Starter |
| Integrations | `/api/v1/integrations` | 3 | Professional |
| Advanced reports | `/api/v1/reports/advanced` | 3 | Professional |
| Financial reports | `/api/v1/financial_reports` | 3 | Professional |
| Multi-location | `/api/v1/locations` | 4 | Business |
| White-label | `/api/v1/white-label` | 5 | Enterprise |

**Dependency:** `require_plan_access(feature: str)` — checks tier level and usage limits

---

## 6. FRONTEND COMPONENTS

### 6.1 SubscriptionModal.tsx
- Modes: upgrade, downgrade, cancel, change-cycle
- Sections: Header, Plan Comparison, Billing Cycle Toggle, Proration Notice, Action Buttons, Loading/Error

### 6.2 BillingSettings.tsx
- Current Plan, Usage Meters, Plan Features, Actions, Payment History, Payment Method

### 6.3 Pricing.tsx (Existing — Done)
- Fetch from API, formatNaira, monthly/yearly toggle, features list

---

## 7. AI FEATURES — Roadmap

AI features (recommendations, no-show forecasting, dynamic pricing, chatbot, sentiment analysis, churn prediction) are **Coming Later** — to be added after all legacy features are fully implemented and stable.

---

## 8. DEPLOYMENT ORDER

1. Deploy migration seed (6 plans)
2. Run Paystack sync script
3. Deploy backend routes + webhook
4. Configure Paystack webhook
5. Deploy frontend modal + billing settings
6. Test end-to-end
7. Update prod env

---

## 9. TESTING CHECKLIST

- [ ] Subscribe to each plan (monthly + yearly)
- [ ] Cancel at period end / immediately
- [ ] Change cycle → proration
- [ ] Upgrade / downgrade (with usage limits)
- [ ] Trial expiry → auto-downgrade
- [ ] Webhook events → state sync
- [ ] Feature gates → limits enforced
- [ ] Frontend flows → end-to-end

---

This file is the complete subscription implementation specification.
