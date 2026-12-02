"""Revenue and financial reporting routes."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_plan_access
from app.lib.deps import db_session, get_current_user, require_roles
from app.models.user import User
from app.services.revenue_service import RevenueService

router = APIRouter(prefix="/revenue", tags=["revenue"])


def get_revenue_service(session: AsyncSession) -> RevenueService:
    """Dependency to create RevenueService with session."""
    return RevenueService(session)


@router.get("/overview", response_model=dict[str, Any])
async def get_revenue_overview(
    period: str = Query("month", pattern="^(day|week|month|year)$"),
    start_date: date | None = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: date | None = Query(default=None, description="End date YYYY-MM-DD"),
    current_user: User = Depends(require_plan_access("reports.advanced")),
    session: AsyncSession = Depends(db_session),
):
    """Get revenue overview with current/previous period comparison."""
    revenue_service = get_revenue_service(session)
    return await revenue_service.get_revenue_overview(
        current_user.tenant_id, period=period, start_date=start_date, end_date=end_date
    )


@router.get("/time-series", response_model=dict[str, Any])
async def get_revenue_time_series(
    period: str = Query("month", pattern="^(day|week|month|year)$"),
    start_date: date | None = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: date | None = Query(default=None, description="End date YYYY-MM-DD"),
    current_user: User = Depends(require_plan_access("reports.advanced")),
    session: AsyncSession = Depends(db_session),
):
    """Get revenue time series data for charts."""
    revenue_service = get_revenue_service(session)
    return await revenue_service.get_revenue_time_series(
        current_user.tenant_id, period=period, start_date=start_date, end_date=end_date
    )


@router.get("/by-service", response_model=dict[str, Any])
async def get_revenue_by_service(
    period: str = Query("month", pattern="^(day|week|month|year)$"),
    start_date: date | None = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: date | None = Query(default=None, description="End date YYYY-MM-DD"),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(require_plan_access("reports.advanced")),
    session: AsyncSession = Depends(db_session),
):
    """Get revenue breakdown by service."""
    revenue_service = get_revenue_service(session)
    return await revenue_service.get_revenue_by_service(
        current_user.tenant_id, period=period, start_date=start_date, end_date=end_date, limit=limit
    )


@router.get("/by-staff", response_model=dict[str, Any])
async def get_revenue_by_staff(
    period: str = Query("month", pattern="^(day|week|month|year)$"),
    start_date: date | None = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: date | None = Query(default=None, description="End date YYYY-MM-DD"),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(require_plan_access("reports.advanced")),
    session: AsyncSession = Depends(db_session),
):
    """Get revenue breakdown by staff member."""
    revenue_service = get_revenue_service(session)
    return await revenue_service.get_revenue_by_staff(
        current_user.tenant_id, period=period, start_date=start_date, end_date=end_date, limit=limit
    )


@router.get("/status-breakdown", response_model=dict[str, Any])
async def get_payment_status_breakdown(
    period: str = Query("month", pattern="^(day|week|month|year)$"),
    start_date: date | None = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: date | None = Query(default=None, description="End date YYYY-MM-DD"),
    current_user: User = Depends(require_plan_access("reports.advanced")),
    session: AsyncSession = Depends(db_session),
):
    """Get payment status breakdown."""
    revenue_service = get_revenue_service(session)
    return await revenue_service.get_payment_status_breakdown(
        current_user.tenant_id, period=period, start_date=start_date, end_date=end_date
    )


@router.get("/refunds", response_model=dict[str, Any])
async def get_refund_breakdown(
    period: str = Query("month", pattern="^(day|week|month|year)$"),
    start_date: date | None = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: date | None = Query(default=None, description="End date YYYY-MM-DD"),
    current_user: User = Depends(require_plan_access("reports.advanced")),
    session: AsyncSession = Depends(db_session),
):
    """Get refund breakdown."""
    revenue_service = get_revenue_service(session)
    return await revenue_service.get_refund_breakdown(
        current_user.tenant_id, period=period, start_date=start_date, end_date=end_date
    )


@router.get("/comprehensive", response_model=dict[str, Any])
async def get_comprehensive_report(
    period: str = Query("month", pattern="^(day|week|month|year)$"),
    start_date: date | None = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: date | None = Query(default=None, description="End date YYYY-MM-DD"),
    current_user: User = Depends(require_plan_access("reports.advanced")),
    session: AsyncSession = Depends(db_session),
):
    """Get comprehensive financial report combining all metrics."""
    revenue_service = get_revenue_service(session)
    return await revenue_service.get_comprehensive_report(
        current_user.tenant_id, period=period, start_date=start_date, end_date=end_date
    )