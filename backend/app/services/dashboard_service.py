from datetime import date, timedelta

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import ChannelDailySummary


async def get_kpis(db: AsyncSession, days: int = 30) -> dict:
    """Return high-level KPIs aggregated from channel_daily_summary for the last N days."""
    cutoff = date.today() - timedelta(days=days)

    stmt = select(
        func.coalesce(func.sum(ChannelDailySummary.total_spend), 0).label("total_spend"),
        func.coalesce(func.sum(ChannelDailySummary.total_revenue), 0).label("total_revenue"),
        func.coalesce(func.avg(ChannelDailySummary.blended_cpa), 0).label("avg_cpa"),
        func.coalesce(func.avg(ChannelDailySummary.aov), 0).label("avg_aov"),
    ).where(ChannelDailySummary.date >= cutoff)

    result = (await db.execute(stmt)).one()

    total_spend = float(result.total_spend)
    total_revenue = float(result.total_revenue)
    roas = round(total_revenue / total_spend, 2) if total_spend > 0 else 0.0

    return {
        "total_spend": round(total_spend, 2),
        "total_revenue": round(total_revenue, 2),
        "roas": roas,
        "avg_cpa": round(float(result.avg_cpa), 2),
        "avg_aov": round(float(result.avg_aov), 2),
        "days": days,
    }


async def get_revenue_timeseries(db: AsyncSession, days: int = 30) -> list[dict]:
    """Return daily revenue and spend aggregated across all channels."""
    cutoff = date.today() - timedelta(days=days)

    stmt = (
        select(
            ChannelDailySummary.date.label("date"),
            func.sum(ChannelDailySummary.total_revenue).label("revenue"),
            func.sum(ChannelDailySummary.total_spend).label("spend"),
        )
        .where(ChannelDailySummary.date >= cutoff)
        .group_by(ChannelDailySummary.date)
        .order_by(ChannelDailySummary.date)
    )

    rows = (await db.execute(stmt)).all()

    return [
        {
            "date": row.date.isoformat(),
            "revenue": round(float(row.revenue), 2),
            "spend": round(float(row.spend), 2),
        }
        for row in rows
    ]
