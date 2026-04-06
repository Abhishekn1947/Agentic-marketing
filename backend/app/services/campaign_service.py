from datetime import date, timedelta

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import Campaign, DailyCampaignMetric, AdCreative


async def get_campaigns(db: AsyncSession) -> list[dict]:
    """Return all campaigns with their last 7-day aggregated metrics."""
    cutoff = date.today() - timedelta(days=7)

    # Sub-query: aggregate last 7 days of metrics per campaign
    metrics_sq = (
        select(
            DailyCampaignMetric.campaign_id,
            func.coalesce(func.sum(DailyCampaignMetric.spend), 0).label("total_spend"),
            func.coalesce(func.sum(DailyCampaignMetric.revenue), 0).label("total_revenue"),
            func.coalesce(func.sum(DailyCampaignMetric.conversions), 0).label("conversions"),
        )
        .where(DailyCampaignMetric.date >= cutoff)
        .group_by(DailyCampaignMetric.campaign_id)
        .subquery()
    )

    stmt = (
        select(
            Campaign,
            metrics_sq.c.total_spend,
            metrics_sq.c.total_revenue,
            metrics_sq.c.conversions,
        )
        .outerjoin(metrics_sq, Campaign.id == metrics_sq.c.campaign_id)
        .order_by(desc(metrics_sq.c.total_revenue))
    )

    rows = (await db.execute(stmt)).all()

    results = []
    for row in rows:
        campaign = row[0]
        total_spend = float(row[1] or 0)
        total_revenue = float(row[2] or 0)
        conversions = int(row[3] or 0)
        roas = round(total_revenue / total_spend, 2) if total_spend > 0 else 0.0
        cpa = round(total_spend / conversions, 2) if conversions > 0 else 0.0

        results.append({
            "id": campaign.id,
            "platform": campaign.platform,
            "campaign_name": campaign.campaign_name,
            "type": campaign.type,
            "status": campaign.status,
            "daily_budget": float(campaign.daily_budget),
            "start_date": campaign.start_date.isoformat() if campaign.start_date else None,
            "end_date": campaign.end_date.isoformat() if campaign.end_date else None,
            "target_audience": campaign.target_audience,
            "total_spend": round(total_spend, 2),
            "total_revenue": round(total_revenue, 2),
            "roas": roas,
            "cpa": cpa,
            "conversions": conversions,
        })

    return results


async def get_campaign_detail(db: AsyncSession, campaign_id: int) -> dict | None:
    """Return campaign info, last 30 days of daily metrics, and associated creatives."""
    # Fetch campaign
    stmt = select(Campaign).where(Campaign.id == campaign_id)
    campaign = (await db.execute(stmt)).scalar_one_or_none()
    if campaign is None:
        return None

    # Fetch last 30 days of daily metrics
    cutoff = date.today() - timedelta(days=30)
    metrics_stmt = (
        select(DailyCampaignMetric)
        .where(
            DailyCampaignMetric.campaign_id == campaign_id,
            DailyCampaignMetric.date >= cutoff,
        )
        .order_by(DailyCampaignMetric.date)
    )
    metrics_rows = (await db.execute(metrics_stmt)).scalars().all()

    # Fetch associated creatives
    creatives_stmt = (
        select(AdCreative)
        .where(AdCreative.campaign_id == campaign_id)
        .order_by(desc(AdCreative.created_date))
    )
    creatives_rows = (await db.execute(creatives_stmt)).scalars().all()

    return {
        "id": campaign.id,
        "platform": campaign.platform,
        "campaign_name": campaign.campaign_name,
        "type": campaign.type,
        "status": campaign.status,
        "daily_budget": float(campaign.daily_budget),
        "start_date": campaign.start_date.isoformat() if campaign.start_date else None,
        "end_date": campaign.end_date.isoformat() if campaign.end_date else None,
        "target_audience": campaign.target_audience,
        "daily_metrics": [
            {
                "date": m.date.isoformat(),
                "impressions": m.impressions,
                "clicks": m.clicks,
                "ctr": float(m.ctr) if m.ctr else 0.0,
                "cpc": float(m.cpc) if m.cpc else 0.0,
                "spend": float(m.spend) if m.spend else 0.0,
                "conversions": m.conversions,
                "revenue": float(m.revenue) if m.revenue else 0.0,
                "roas": float(m.roas) if m.roas else 0.0,
                "cpa": float(m.cpa) if m.cpa else 0.0,
                "aov": float(m.aov) if m.aov else 0.0,
                "cart_adds": m.cart_adds,
                "checkout_starts": m.checkout_starts,
            }
            for m in metrics_rows
        ],
        "creatives": [
            {
                "id": c.id,
                "creative_name": c.creative_name,
                "format": c.format,
                "headline": c.headline,
                "image_url": c.image_url,
                "status": c.status,
                "created_date": c.created_date.isoformat() if c.created_date else None,
            }
            for c in creatives_rows
        ],
    }
