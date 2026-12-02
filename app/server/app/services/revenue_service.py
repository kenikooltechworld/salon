"""Revenue analytics service for comprehensive financial reporting."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select, extract
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment
from app.models.refund import Refund
from app.models.service import Service
from app.models.staff import Staff
from app.models.user import User
from app.models.appointment import Appointment


class RevenueService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_revenue_overview(
        self,
        tenant_id: uuid.UUID,
        period: str = "month",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Any]:
        """Get revenue overview with current/previous period comparison."""
        now = datetime.utcnow()
        
        if start_date is None or end_date is None:
            if period == "day":
                start_date = now.date()
                end_date = start_date + timedelta(days=1)
                prev_start = start_date - timedelta(days=1)
                prev_end = start_date
            elif period == "week":
                start_date = now.date() - timedelta(days=now.weekday())
                end_date = start_date + timedelta(days=7)
                prev_start = start_date - timedelta(days=7)
                prev_end = start_date
            elif period == "month":
                start_date = now.replace(day=1).date()
                end_date = (start_date.replace(day=28) + timedelta(days=4)).replace(day=1)
                prev_start = (start_date - timedelta(days=1)).replace(day=1)
                prev_end = start_date
            else:  # year
                start_date = now.replace(month=1, day=1).date()
                end_date = start_date.replace(year=now.year + 1)
                prev_start = start_date.replace(year=now.year - 1)
                prev_end = start_date
        else:
            delta = end_date - start_date
            prev_end = start_date
            prev_start = start_date - delta

        # Current period revenue
        current_stmt = select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.tenant_id == tenant_id,
            Payment.status == "success",
            Payment.created_at >= start_date,
            Payment.created_at < end_date,
        )
        current_result = await self.session.execute(current_stmt)
        current_revenue = float(current_result.scalar() or 0)

        # Previous period revenue
        prev_stmt = select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.tenant_id == tenant_id,
            Payment.status == "success",
            Payment.created_at >= prev_start,
            Payment.created_at < prev_end,
        )
        prev_result = await self.session.execute(prev_stmt)
        prev_revenue = float(prev_result.scalar() or 0)

        # Refunds for current period
        refund_stmt = select(func.coalesce(func.sum(Refund.amount), 0)).where(
            Refund.tenant_id == tenant_id,
            Refund.status == "success",
            Refund.created_at >= start_date,
            Refund.created_at < end_date,
        )
        refund_result = await self.session.execute(refund_stmt)
        refunds = float(refund_result.scalar() or 0)

        net_revenue = current_revenue - refunds
        
        growth_percentage = 0.0
        if prev_revenue > 0:
            growth_percentage = ((current_revenue - prev_revenue) / prev_revenue) * 100

        return {
            "period": period,
            "currentRevenue": round(current_revenue, 2),
            "previousRevenue": round(prev_revenue, 2),
            "refunds": round(refunds, 2),
            "netRevenue": round(net_revenue, 2),
            "growthPercentage": round(growth_percentage, 2),
            "trend": "up" if growth_percentage > 0 else "down" if growth_percentage < 0 else "neutral",
            "startDate": start_date.isoformat(),
            "endDate": end_date.isoformat(),
        }

    async def get_revenue_time_series(
        self,
        tenant_id: uuid.UUID,
        period: str = "month",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Any]:
        """Get revenue time series data for charts (daily/weekly/monthly)."""
        now = datetime.utcnow()
        
        if start_date is None or end_date is None:
            if period == "day":
                start_date = now.date()
                end_date = start_date + timedelta(days=1)
            elif period == "week":
                start_date = now.date() - timedelta(days=now.weekday())
                end_date = start_date + timedelta(days=7)
            elif period == "month":
                start_date = now.replace(day=1).date()
                end_date = (start_date.replace(day=28) + timedelta(days=4)).replace(day=1)
            else:  # year
                start_date = now.replace(month=1, day=1).date()
                end_date = start_date.replace(year=now.year + 1)

        if period == "day":
            # Hourly breakdown for a single day
            stmt = select(
                extract("hour", Payment.created_at).label("hour"),
                func.coalesce(func.sum(Payment.amount), 0).label("revenue"),
            ).where(
                Payment.tenant_id == tenant_id,
                Payment.status == "success",
                Payment.created_at >= start_date,
                Payment.created_at < end_date,
            ).group_by("hour").order_by("hour")
        elif period == "week":
            # Daily breakdown for a week
            stmt = select(
                func.date_trunc("day", Payment.created_at).label("day"),
                func.coalesce(func.sum(Payment.amount), 0).label("revenue"),
            ).where(
                Payment.tenant_id == tenant_id,
                Payment.status == "success",
                Payment.created_at >= start_date,
                Payment.created_at < end_date,
            ).group_by("day").order_by("day")
        elif period == "month":
            # Daily breakdown for a month
            stmt = select(
                func.date_trunc("day", Payment.created_at).label("day"),
                func.coalesce(func.sum(Payment.amount), 0).label("revenue"),
            ).where(
                Payment.tenant_id == tenant_id,
                Payment.status == "success",
                Payment.created_at >= start_date,
                Payment.created_at < end_date,
            ).group_by("day").order_by("day")
        else:
            # Monthly breakdown for a year
            stmt = select(
                func.date_trunc("month", Payment.created_at).label("month"),
                func.coalesce(func.sum(Payment.amount), 0).label("revenue"),
            ).where(
                Payment.tenant_id == tenant_id,
                Payment.status == "success",
                Payment.created_at >= start_date,
                Payment.created_at < end_date,
            ).group_by("month").order_by("month")

        result = await self.session.execute(stmt)
        rows = result.all()

        data = []
        for row in rows:
            if period == "day":
                label = f"{int(row.hour):02d}:00"
                date_key = row.hour
            elif period in ("week", "month"):
                date_key = row.day.date() if hasattr(row.day, 'date') else row.day
                label = date_key.strftime("%b %d")
            else:
                date_key = row.month.date() if hasattr(row.month, 'date') else row.month
                label = date_key.strftime("%b %Y")
            
            data.append({
                "date": str(date_key),
                "revenue": round(float(row.revenue), 2),
                "label": label,
            })

        # Fill in missing dates with zero revenue
        filled_data = self._fill_missing_dates(data, period, start_date, end_date)
        
        return {
            "period": period,
            "data": filled_data,
            "totalRevenue": round(sum(d["revenue"] for d in filled_data), 2),
        }

    def _fill_missing_dates(self, data: list[dict], period: str, start_date: date, end_date: date) -> list[dict]:
        """Fill missing dates with zero revenue."""
        existing = {d["date"]: d for d in data}
        filled = []
        current = start_date
        
        if period == "day":
            # For day period, we use hours 0-23
            for hour in range(24):
                date_key = str(hour)
                if date_key in existing:
                    filled.append(existing[date_key])
                else:
                    filled.append({
                        "date": date_key,
                        "revenue": 0.0,
                        "label": f"{hour:02d}:00",
                    })
        elif period == "week":
            for i in range(7):
                day = start_date + timedelta(days=i)
                date_key = day.isoformat()
                if date_key in existing:
                    filled.append(existing[date_key])
                else:
                    filled.append({
                        "date": date_key,
                        "revenue": 0.0,
                        "label": day.strftime("%b %d"),
                    })
        elif period == "month":
            days_in_month = (end_date - start_date).days
            for i in range(days_in_month):
                day = start_date + timedelta(days=i)
                date_key = day.isoformat()
                if date_key in existing:
                    filled.append(existing[date_key])
                else:
                    filled.append({
                        "date": date_key,
                        "revenue": 0.0,
                        "label": day.strftime("%b %d"),
                    })
        else:  # year
            for month in range(1, 13):
                month_date = date(start_date.year, month, 1)
                date_key = month_date.isoformat()
                if date_key in existing:
                    filled.append(existing[date_key])
                else:
                    filled.append({
                        "date": date_key,
                        "revenue": 0.0,
                        "label": month_date.strftime("%b %Y"),
                    })
        
        return filled

    async def get_revenue_by_service(
        self,
        tenant_id: uuid.UUID,
        period: str = "month",
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Get revenue breakdown by service."""
        now = datetime.utcnow()
        
        if start_date is None or end_date is None:
            if period == "day":
                start_date = now.date()
                end_date = start_date + timedelta(days=1)
            elif period == "week":
                start_date = now.date() - timedelta(days=now.weekday())
                end_date = start_date + timedelta(days=7)
            elif period == "month":
                start_date = now.replace(day=1).date()
                end_date = (start_date.replace(day=28) + timedelta(days=4)).replace(day=1)
            else:
                start_date = now.replace(month=1, day=1).date()
                end_date = start_date.replace(year=now.year + 1)

        stmt = select(
            Service.name,
            func.coalesce(func.sum(Payment.amount), 0).label("revenue"),
            func.count(Payment.id).label("count"),
        ).join(
            Service, Payment.service_id == Service.id
        ).where(
            Payment.tenant_id == tenant_id,
            Payment.status == "success",
            Payment.created_at >= start_date,
            Payment.created_at < end_date,
            Payment.service_id.isnot(None),
        ).group_by(Service.name).order_by(func.sum(Payment.amount).desc()).limit(limit)

        result = await self.session.execute(stmt)
        rows = result.all()

        total_revenue = sum(float(row.revenue) for row in rows)
        
        data = []
        for row in rows:
            revenue = float(row.revenue)
            percentage = (revenue / total_revenue * 100) if total_revenue > 0 else 0
            data.append({
                "serviceName": row.name,
                "revenue": round(revenue, 2),
                "count": row.count,
                "percentage": round(percentage, 2),
            })

        return {
            "period": period,
            "totalRevenue": round(total_revenue, 2),
            "services": data,
        }

    async def get_revenue_by_staff(
        self,
        tenant_id: uuid.UUID,
        period: str = "month",
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Get revenue breakdown by staff member."""
        now = datetime.utcnow()
        
        if start_date is None or end_date is None:
            if period == "day":
                start_date = now.date()
                end_date = start_date + timedelta(days=1)
            elif period == "week":
                start_date = now.date() - timedelta(days=now.weekday())
                end_date = start_date + timedelta(days=7)
            elif period == "month":
                start_date = now.replace(day=1).date()
                end_date = (start_date.replace(day=28) + timedelta(days=4)).replace(day=1)
            else:
                start_date = now.replace(month=1, day=1).date()
                end_date = start_date.replace(year=now.year + 1)

        stmt = select(
            Staff.id,
            User.first_name,
            User.last_name,
            func.coalesce(func.sum(Payment.amount), 0).label("revenue"),
            func.count(Payment.id).label("count"),
        ).join(
            User, Staff.user_id == User.id
        ).join(
            Payment, Payment.staff_id == Staff.id
        ).where(
            Payment.tenant_id == tenant_id,
            Payment.status == "success",
            Payment.created_at >= start_date,
            Payment.created_at < end_date,
            Payment.staff_id.isnot(None),
        ).group_by(Staff.id, User.first_name, User.last_name).order_by(func.sum(Payment.amount).desc()).limit(limit)

        result = await self.session.execute(stmt)
        rows = result.all()

        total_revenue = sum(float(row.revenue) for row in rows)
        
        data = []
        for idx, row in enumerate(rows, 1):
            revenue = float(row.revenue)
            percentage = (revenue / total_revenue * 100) if total_revenue > 0 else 0
            data.append({
                "rank": idx,
                "staffId": str(row.id),
                "staffName": f"{row.first_name} {row.last_name}".strip(),
                "revenue": round(revenue, 2),
                "count": row.count,
                "percentage": round(percentage, 2),
            })

        return {
            "period": period,
            "totalRevenue": round(total_revenue, 2),
            "staff": data,
        }

    async def get_payment_status_breakdown(
        self,
        tenant_id: uuid.UUID,
        period: str = "month",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Any]:
        """Get payment status breakdown."""
        now = datetime.utcnow()
        
        if start_date is None or end_date is None:
            if period == "day":
                start_date = now.date()
                end_date = start_date + timedelta(days=1)
            elif period == "week":
                start_date = now.date() - timedelta(days=now.weekday())
                end_date = start_date + timedelta(days=7)
            elif period == "month":
                start_date = now.replace(day=1).date()
                end_date = (start_date.replace(day=28) + timedelta(days=4)).replace(day=1)
            else:
                start_date = now.replace(month=1, day=1).date()
                end_date = start_date.replace(year=now.year + 1)

        stmt = select(
            Payment.status,
            func.count(Payment.id).label("count"),
            func.coalesce(func.sum(Payment.amount), 0).label("amount"),
        ).where(
            Payment.tenant_id == tenant_id,
            Payment.created_at >= start_date,
            Payment.created_at < end_date,
        ).group_by(Payment.status)

        result = await self.session.execute(stmt)
        rows = result.all()

        total_payments = sum(row.count for row in rows)
        total_amount = sum(float(row.amount) for row in rows)
        
        breakdown = []
        for row in rows:
            amount = float(row.amount)
            count = row.count
            breakdown.append({
                "status": row.status,
                "count": count,
                "amount": round(amount, 2),
                "countPercentage": round((count / total_payments * 100) if total_payments > 0 else 0, 2),
                "amountPercentage": round((amount / total_amount * 100) if total_amount > 0 else 0, 2),
            })

        return {
            "period": period,
            "totalPayments": total_payments,
            "totalAmount": round(total_amount, 2),
            "breakdown": breakdown,
        }

    async def get_refund_breakdown(
        self,
        tenant_id: uuid.UUID,
        period: str = "month",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Any]:
        """Get refund breakdown."""
        now = datetime.utcnow()
        
        if start_date is None or end_date is None:
            if period == "day":
                start_date = now.date()
                end_date = start_date + timedelta(days=1)
            elif period == "week":
                start_date = now.date() - timedelta(days=now.weekday())
                end_date = start_date + timedelta(days=7)
            elif period == "month":
                start_date = now.replace(day=1).date()
                end_date = (start_date.replace(day=28) + timedelta(days=4)).replace(day=1)
            else:
                start_date = now.replace(month=1, day=1).date()
                end_date = start_date.replace(year=now.year + 1)

        stmt = select(
            Refund.status,
            func.count(Refund.id).label("count"),
            func.coalesce(func.sum(Refund.amount), 0).label("amount"),
        ).where(
            Refund.tenant_id == tenant_id,
            Refund.created_at >= start_date,
            Refund.created_at < end_date,
        ).group_by(Refund.status)

        result = await self.session.execute(stmt)
        rows = result.all()

        total_refunds = sum(row.count for row in rows)
        total_amount = sum(float(row.amount) for row in rows)
        
        breakdown = []
        for row in rows:
            amount = float(row.amount)
            count = row.count
            breakdown.append({
                "status": row.status,
                "count": count,
                "amount": round(amount, 2),
                "countPercentage": round((count / total_refunds * 100) if total_refunds > 0 else 0, 2),
                "amountPercentage": round((amount / total_amount * 100) if total_amount > 0 else 0, 2),
            })

        return {
            "period": period,
            "totalRefunds": total_refunds,
            "totalAmount": round(total_amount, 2),
            "breakdown": breakdown,
        }

    async def get_comprehensive_report(
        self,
        tenant_id: uuid.UUID,
        period: str = "month",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Any]:
        """Get comprehensive financial report combining all metrics."""
        overview = await self.get_revenue_overview(tenant_id, period, start_date, end_date)
        time_series = await self.get_revenue_time_series(tenant_id, period, start_date, end_date)
        by_service = await self.get_revenue_by_service(tenant_id, period, start_date, end_date)
        by_staff = await self.get_revenue_by_staff(tenant_id, period, start_date, end_date)
        payment_breakdown = await self.get_payment_status_breakdown(tenant_id, period, start_date, end_date)
        refund_breakdown = await self.get_refund_breakdown(tenant_id, period, start_date, end_date)

        return {
            "overview": overview,
            "timeSeries": time_series,
            "byService": by_service,
            "byStaff": by_staff,
            "payments": payment_breakdown,
            "refunds": refund_breakdown,
        }