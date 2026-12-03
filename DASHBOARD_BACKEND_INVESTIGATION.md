# Dashboard Backend Investigation Report

**Date:** 2026-12-03  
**Repositories:** 
- Legacy: `KenikoolSalon/backend/` (MongoDB + FastAPI)
- Rebuild: `app/server/` (PostgreSQL + FastAPI + SQLAlchemy)

---

## Executive Summary

| Backend | Dashboard Routes | Files | Service Layer |
|---------|------------------|-------|---------------|
| **Legacy** | 8 endpoints | `app/routes/owner_dashboard.py`, `app/services/owner_dashboard_service.py` | `OwnerDashboardService` class |
| **Rebuild** | 9 endpoints (8 functions) | `app/api/v1/routes/settings.py` (lines 397-1167) | Inline in routes + uses existing models/services |
| **Total** | **17 endpoints** | 3 files | 1 dedicated service + inline logic |

---

## Legacy Backend — `KenikoolSalon/backend`

### File: `app/routes/owner_dashboard.py` (479 lines)

**Router:** `APIRouter(prefix="/owner/dashboard", tags=["owner-dashboard"])`  
**Auth:** `_require_owner_or_manager(current_user)` — requires "Owner" or "Manager" role

| # | Method | Endpoint | Description | Caching |
|---|--------|----------|-------------|---------|
| 1 | GET | `/metrics` | Aggregate all dashboard metrics in single call: revenue (current/previous/trend), appointments (today/week/month), satisfaction (score/count), staff utilization (%/hours), pending payments (count/amount/oldest), inventory status (low stock/expiring) | 30s TTL via `cache` |
| 2 | GET | `/appointments` | Upcoming appointments (internal + public bookings), paginated (`limit` 5-50, `offset`), sorted chronologically | None |
| 3 | GET | `/pending-actions` | Pending actions requiring attention: pending payments (high priority if ≥3 days), staff time-off requests (medium). Sorted by priority + due date. | None |
| 4 | GET | `/revenue-analytics` | Revenue time series: daily/weekly/monthly; revenue by service; top 5 staff by revenue; total, average daily, growth % | 1hr TTL |
| 5 | GET | `/staff-performance` | Top 5 staff by revenue with: revenue rank, utilization %, satisfaction score, attendance %, previous period revenue, growth % | 1hr TTL |
| 6 | GET | `/data-status` | **Debug/troubleshooting:** Counts of key entities (appointments, payments, staff, services, customers) + `hasData` boolean + recommendations for missing data | None |
| 7 | POST | `/pending-actions/{action_id}/complete` | Marks action complete: payment → `status=success`; time-off → `status=approved`; invalidates cache | Invalidates metrics cache |
| 8 | POST | `/pending-actions/{action_id}/dismiss` | Dismisses action: payment → `status=failed`; time-off → `status=denied`; invalidates cache | Invalidates metrics cache |

**Response wrapper:** All endpoints return `{ "success": true, "data": {...}, "error": null }`

---

### File: `app/services/owner_dashboard_service.py` (1178 lines)

**Class:** `OwnerDashboardService`  
**Caching:** In-memory with `cache` module (TTL 30s for metrics, 1hr for analytics/performance)

**Methods:**

| Method | Description | Key Implementation |
|--------|-------------|-------------------|
| `get_all_metrics(tenant_id, use_cache=True)` | Orchestrates all 6 metric sub-calls; returns combined dict | Cached 30s |
| `_get_revenue_metrics(tenant_id)` | Current/previous month revenue via MongoDB aggregation pipeline | `db.payments.aggregate` |
| `_get_appointment_metrics(tenant_id)` | Today/week/month/prev-month counts via aggregation | `db.appointments.aggregate` |
| `_get_satisfaction_metrics(tenant_id)` | Avg staff rating from `staff` collection | `db.staff.aggregate` |
| `_get_utilization_metrics(tenant_id)` | Booked hours / available hours (staff_count × 40) this week | `db.appointments.aggregate` |
| `_get_pending_payments(tenant_id)` | Count, total amount, oldest date of pending payments | `db.payments.aggregate` |
| `_get_inventory_status(tenant_id)` | Low stock (qty < reorder_level) + expiring within 30 days | MongoEngine queries |
| `invalidate_cache(tenant_id)` | Deletes `dashboard_metrics:{tenant_id}` from cache | — |
| `get_upcoming_appointments(tenant_id, limit, offset)` | Merges internal Appointment + PublicBooking; batch-fetches related objects | MongoEngine + Python merge |
| `get_pending_actions(tenant_id, limit)` | Aggregates: pending payments (high), time-off requests (medium); sorted priority | MongoEngine |
| `get_revenue_analytics(tenant_id, period, days)` | Daily/weekly/monthly revenue; by service; by staff; growth vs previous period | Cached 1hr |
| `get_staff_performance(tenant_id)` | Top 5 staff: revenue, utilization, satisfaction, attendance; averages | Cached 1hr |
| `mark_action_complete(tenant_id, action_id)` | Finds Payment/TimeOffRequest by ID; updates status; invalidates cache | MongoEngine |
| `dismiss_action(tenant_id, action_id)` | Finds Payment/TimeOffRequest by ID; updates status; invalidates cache | MongoEngine |

**Models used:** `Payment`, `Appointment`, `Inventory`, `Staff`, `TimeOffRequest`, `PublicBooking`, `Customer`, `Service`, `User`, `AttendanceRecord`

---

## Rebuild Backend — `app/server`

### File: `app/api/v1/routes/settings.py` (lines 397-1167, ~770 lines)

**Router:** `APIRouter(tags=["settings", "owner-dashboard"])`  
**Auth:** `_require_dashboard_access(current_user)` (owner/admin/manager) or `_require_owner(current_user)` (owner/admin only)

| # | Method | Endpoint | Line | Description | Auth |
|---|--------|----------|------|-------------|------|
| 1 | GET | `/owner/dashboard/metrics` | 397 | **6 metric groups:** revenue (current/previous/trend%), appointments (today/week/month/trend), satisfaction (avg rating/count), staffUtilization (booked/available hours, %), pendingPayments (count/amount/oldest), inventoryStatus (lowStock/expiring) | `_require_dashboard_access` |
| 2 | GET | `/owner/dashboard/pending-actions` | 562 | Pending payments + staff time-off requests; prioritized (high/medium); limited | `_require_dashboard_access` |
| 3 | POST | `/owner/dashboard/pending-actions/{action_id}/complete` | 613 | Delegates to `_resolve_dashboard_action(action_id, type, "complete")` | `_require_dashboard_access` |
| 4 | POST | `/owner/dashboard/pending-actions/{action_id}/dismiss` | 624 | Delegates to `_resolve_dashboard_action(action_id, type, "dismiss")` | `_require_dashboard_access` |
| 5 | GET | `/owner/dashboard/appointments` | 686 | Filter by `status` (upcoming/past/all); pagination (`limit` 1-50, `offset`); joins customer/service/staff names | `_require_dashboard_access` |
| 6 | GET | `/owner/dashboard/revenue-analytics` | 762 | Period (daily/weekly/monthly), days; daily/weekly/monthly revenue arrays; byService; byStaff (top 5); total, avg daily, growth% | `_require_dashboard_access` |
| 7 | GET | `/owner/dashboard/revenue` | 877 | **Owner only**; current vs last month revenue (from Appointment.price); daily/weekly/monthly revenue; by service (top 5); by staff (top 5) | `_require_owner` |
| 8 | GET | `/owner/dashboard/staff` | 1032 | **Same handler as 9** | `_require_dashboard_access` |
| 9 | GET | `/owner/dashboard/staff-performance` | 1033 | Top staff by revenue with: revenue rank, utilization %, satisfaction, attendance %, previous period revenue, growth %; averages across all staff | `_require_dashboard_access` |

**Helper functions (internal):**
- `_require_owner(user)` — lines 55-57
- `_require_dashboard_access(user)` — lines 60-64
- `_resolve_dashboard_action(action_id, action_type, resolution, user, session)` — lines 635-683: resolves payment (success/failed) or time-off (approved/denied)
- `DashboardActionResolutionRequest` Pydantic model — line 65-68

**Models used:** `Appointment`, `Payment`, `Staff`, `TimeOffRequest`, `InventoryItem`, `Customer`, `Service`, `User`, `AttendanceRecord`, `Subscription`

---

## Feature Comparison Matrix

| Feature | Legacy | Rebuild | Notes |
|---------|--------|---------|-------|
| **Metrics Overview** | ✅ Single `/metrics` | ✅ `/metrics` (more detailed inventory) | Legacy caches 30s; Rebuild computes fresh |
| **Appointments List** | ✅ `/appointments` (internal + public) | ✅ `/appointments` (status filter, joins) | Rebuild adds status filter + joins |
| **Pending Actions** | ✅ `/pending-actions` (payments, time-off) | ✅ `/pending-actions` (same) | Both prioritize high/medium |
| **Action Resolution** | ✅ POST complete/dismiss | ✅ POST complete/dismiss | Both update underlying records |
| **Revenue Analytics** | ✅ `/revenue-analytics` (period, byService, byStaff) | ✅ `/revenue-analytics` (same + growth%) | Rebuild has separate `/revenue` |
| **Revenue Summary** | ❌ | ✅ `/revenue` (current/last month, trends) | Rebuild-only endpoint |
| **Staff Performance** | ✅ `/staff-performance` (top 5 + averages) | ✅ `/staff-performance` (same + revenue rank) | Both cached 1hr |
| **Data Status Debug** | ✅ `/data-status` (counts + recommendations) | ❌ | Legacy-only troubleshooting endpoint |
| **Inventory in Metrics** | ✅ Low stock + expiring | ✅ Low stock + expiring | Both |
| **Auth** | Owner/Manager | Dashboard access (owner/admin/manager) | Slightly different role checks |

---

## Total Route Count

| Backend | GET | POST | Total Endpoints | Unique Handler Functions |
|---------|-----|------|-----------------|--------------------------|
| Legacy | 6 | 2 | **8** | 8 |
| Rebuild | 7 | 2 | **9** | 8 (staff + staff-performance share handler) |
| **Combined** | **13** | **4** | **17** | **16** |

---

## Data Models & Queries

### Legacy (MongoDB/MongoEngine)
- Uses **aggregation pipelines** heavily for metrics (single-query efficiency)
- Caches via in-memory `cache` module (TTL-based)
- Batch-fetches related objects to avoid N+1
- Models: `Payment`, `Appointment`, `Inventory`, `Staff`, `TimeOffRequest`, `PublicBooking`, `Customer`, `Service`, `User`, `AttendanceRecord`

### Rebuild (PostgreSQL/SQLAlchemy async)
- Uses **SQLAlchemy async queries** with `func.count`, `func.sum`, `func.avg`, `func.extract`
- No explicit caching layer in routes (metrics computed fresh each call)
- Joins for related names (customer/service/staff)
- Models: `Appointment`, `Payment`, `Staff`, `TimeOffRequest`, `InventoryItem`, `Customer`, `Service`, `User`, `AttendanceRecord`, `Subscription`

---

## Files Referenced

### Legacy
- `KenikoolSalon/backend/app/routes/owner_dashboard.py` — 479 lines
- `KenikoolSalon/backend/app/services/owner_dashboard_service.py` — 1178 lines

### Rebuild
- `app/server/app/api/v1/routes/settings.py` — lines 1-1167 (dashboard routes: 397-1167)

---

## Observations

1. **High overlap:** Both backends implement nearly identical dashboard features (metrics, appointments, pending actions, revenue analytics, staff performance).

2. **Legacy has more sophisticated caching:** 30s for metrics, 1hr for analytics/performance via dedicated `cache` module. Rebuild computes fresh each request.

3. **Legacy has debug endpoint:** `/data-status` helps troubleshoot empty dashboards.

4. **Rebuild splits revenue:** Two revenue endpoints — `/revenue-analytics` (detailed) + `/revenue` (summary with current/last month).

5. **Auth differs slightly:** Legacy requires "Owner" or "Manager"; Rebuild uses `_require_dashboard_access` (includes manager) and `_require_owner` (owner/admin only).

6. **Shared models:** Both use Payment, Appointment, Staff, TimeOffRequest, User, Customer, Service, AttendanceRecord. Legacy adds Inventory, PublicBooking.

7. **No dashboard routes elsewhere:** No other files in either backend define `/owner/dashboard/*` routes.

---

## Recommendation

Since both backends have fully implemented, overlapping dashboard APIs:
- **If migrating to rebuild:** The rebuild backend already covers all legacy dashboard features (plus `/revenue` summary). Legacy service can be deprecated.
- **If keeping both:** Ensure consistent response shapes (legacy wraps in `{success, data, error}`; rebuild returns raw data).
- **Cache consideration:** Rebuild may benefit from adding Redis/in-memory caching for `/metrics` and `/revenue-analytics` to match legacy performance.

---

*Generated by automated investigation on 2026-12-03*