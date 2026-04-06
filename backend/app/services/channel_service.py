from datetime import date, timedelta

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import ChannelDailySummary


async def get_channel_summary(db: AsyncSession, days: int = 30) -> list[dict]:
    """Return per-channel aggregated totals for the last N days."""
    cutoff = date.today() - timedelta(days=days)

    stmt = (
        select(
            ChannelDailySummary.channel,
            func.sum(ChannelDailySummary.total_spend).label("spend"),
            func.sum(ChannelDailySummary.total_revenue).label("revenue"),
            func.sum(ChannelDailySummary.orders).label("orders"),
            func.sum(ChannelDailySummary.new_customers).label("new_customers"),
            func.sum(ChannelDailySummary.returning_customers).label("returning_customers"),
        )
        .where(ChannelDailySummary.date >= cutoff)
        .group_by(ChannelDailySummary.channel)
        .order_by(func.sum(ChannelDailySummary.total_revenue).desc())
    )

    rows = (await db.execute(stmt)).all()

    results = []
    for row in rows:
        spend = float(row.spend or 0)
        revenue = float(row.revenue or 0)
        orders = int(row.orders or 0)
        roas = round(revenue / spend, 2) if spend > 0 else 0.0
        cpa = round(spend / orders, 2) if orders > 0 else 0.0

        results.append({
            "channel": row.channel,
            "spend": round(spend, 2),
            "revenue": round(revenue, 2),
            "roas": roas,
            "cpa": cpa,
            "orders": orders,
            "new_customers": int(row.new_customers or 0),
            "returning_customers": int(row.returning_customers or 0),
        })

    return results


async def get_channel_timeseries(db: AsyncSession, days: int = 30) -> list[dict]:
    """Return daily spend and revenue broken out by channel."""
    cutoff = date.today() - timedelta(days=days)

    stmt = (
        select(
            ChannelDailySummary.date,
            ChannelDailySummary.channel,
            ChannelDailySummary.total_spend,
            ChannelDailySummary.total_revenue,
        )
        .where(ChannelDailySummary.date >= cutoff)
        .order_by(ChannelDailySummary.date, ChannelDailySummary.channel)
    )

    rows = (await db.execute(stmt)).all()

    return [
        {
            "date": row.date.isoformat(),
            "channel": row.channel,
            "spend": round(float(row.total_spend or 0), 2),
            "revenue": round(float(row.total_revenue or 0), 2),
        }
        for row in rows
    ]
