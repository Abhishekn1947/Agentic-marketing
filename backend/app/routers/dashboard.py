"""
Dashboard Endpoints — Aggregated marketing KPIs and timeseries.

Data sources: channel_daily_summary (aggregated from Google Ads, Meta Ads, Klaviyo, Affiliate networks)
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.services import dashboard_service

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard & KPIs"])


@router.get(
    "/kpis",
    summary="Get marketing KPIs",
    description="""
Returns aggregated Key Performance Indicators across all marketing channels.

**Metrics returned:**
- **total_spend** — Total ad spend across Google, Meta, Affiliate (USD)
- **total_revenue** — Total revenue attributed to marketing channels (USD)
- **roas** — Return on Ad Spend (revenue / spend). Target: >3.0x
- **avg_cpa** — Average Cost Per Acquisition (spend / conversions). Lower is better.
- **avg_aov** — Average Order Value (revenue / orders)

**Data source:** `channel_daily_summary` table — aggregated from Google Ads API, Meta Marketing API, Klaviyo, and Affiliate networks.
    """,
)
async def get_kpis(
    days: int = Query(30, description="Number of days to aggregate (7, 30, 90)", ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    return await dashboard_service.get_kpis(db, days)


@router.get(
    "/revenue-timeseries",
    summary="Get daily revenue and spend timeseries",
    description="""
Returns daily revenue and spend data points for charting trends.

Each data point contains:
- **date** — Calendar date (YYYY-MM-DD)
- **revenue** — Total revenue across all channels for that day
- **spend** — Total ad spend across all paid channels for that day

**Data source:** `channel_daily_summary` table — aggregated daily from all marketing platform APIs.
    """,
)
async def get_revenue_timeseries(
    days: int = Query(30, description="Number of days of history", ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    return await dashboard_service.get_revenue_timeseries(db, days)
