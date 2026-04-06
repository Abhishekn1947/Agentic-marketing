"""
Campaigns & Creatives Router
=============================

Surfaces campaign-level performance data aggregated from multiple ad
platforms:

- **Google Ads API** -- Search, Shopping, Display, and Video campaigns
  synced nightly via the ``google-ads`` service account.
- **Meta Marketing API** -- Facebook and Instagram campaigns synced via
  the Marketing API with the ``ads_read`` permission scope.

Each campaign row stores platform-normalised metrics (impressions,
clicks, spend, conversions, revenue) so the frontend can render a
unified table regardless of the originating ad network.
"""

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.models import Campaign
from backend.app.services import campaign_service

router = APIRouter(prefix="/api/campaigns", tags=["Campaigns & Creatives"])


class StatusUpdate(BaseModel):
    """Request body for toggling a campaign's status."""

    status: str = Field(
        ...,
        description="Target status for the campaign. Accepted values: 'active' or 'paused'.",
    )


@router.get(
    "",
    summary="List all campaigns",
    description="""
Return every campaign stored in the database with platform-normalised
performance metrics.

**Returned fields per campaign:**

| Field | Description |
|---|---|
| `id` | Internal primary key |
| `platform` | Originating ad platform (`google_ads` or `meta`) |
| `name` | Campaign name as it appears in the ad platform |
| `status` | Current status -- `active` or `paused` |
| `impressions` | Total ad impressions served |
| `clicks` | Total clicks on the ad unit |
| `spend` | Total amount spent in USD |
| `conversions` | Attributed conversion count (platform-reported) |
| `revenue` | Attributed revenue in USD |
| `roas` | Return on Ad Spend = revenue / spend |
| `ctr` | Click-through rate = clicks / impressions |

**Data source:** Nightly sync from Google Ads API and Meta Marketing API.

**Use cases:** Campaign performance table, spend-vs-revenue charts,
identifying underperforming campaigns.
    """,
)
async def list_campaigns(db: AsyncSession = Depends(get_db)):
    return await campaign_service.get_campaigns(db)


@router.get(
    "/{campaign_id}",
    summary="Get campaign detail",
    description="""
Retrieve detailed performance data for a single campaign, including
daily time-series metrics and creative-level breakdowns.

**Response includes:**

- **Campaign metadata** -- name, platform, status, date range.
- **Aggregate metrics** -- impressions, clicks, spend, conversions,
  revenue, ROAS, CTR, CPA (Cost Per Acquisition = spend / conversions).
- **Daily time-series** -- one row per day with the same metric columns,
  useful for sparklines and trend charts.
- **Creative breakdown** -- per-ad-creative performance so users can
  identify which headlines, images, or videos drive the best results.

**Data source:** Google Ads API / Meta Marketing API (synced nightly).

**Use cases:** Campaign drill-down view, daily trend analysis, creative
A/B comparison.
    """,
)
async def get_campaign_detail(
    campaign_id: int = Path(
        ..., description="Unique internal ID of the campaign to retrieve."
    ),
    db: AsyncSession = Depends(get_db),
):
    result = await campaign_service.get_campaign_detail(db, campaign_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return result


@router.put(
    "/{campaign_id}/status",
    summary="Update campaign status",
    description="""
Toggle a campaign between **active** and **paused** states.

This endpoint updates the local database record only; it does **not**
propagate the change back to Google Ads or Meta. A separate background
job picks up status changes and pushes them to the respective ad
platform API.

**Request body:**

| Field | Type | Description |
|---|---|---|
| `status` | string | `"active"` to enable delivery, `"paused"` to stop delivery |

**Responses:**

- `200` -- Status updated successfully. Returns `{ campaign_id, status }`.
- `400` -- Invalid status value (must be `"active"` or `"paused"`).
- `404` -- No campaign found with the given ID.

**Use cases:** Pause underperforming campaigns directly from the
dashboard, reactivate campaigns after budget approval.
    """,
)
async def update_campaign_status(
    body: StatusUpdate,
    campaign_id: int = Path(
        ..., description="Unique internal ID of the campaign to update."
    ),
    db: AsyncSession = Depends(get_db),
):
    if body.status not in ("active", "paused"):
        raise HTTPException(status_code=400, detail="Status must be 'active' or 'paused'")

    stmt = (
        update(Campaign)
        .where(Campaign.id == campaign_id)
        .values(status=body.status)
    )
    result = await db.execute(stmt)
    await db.commit()

    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Campaign not found")

    return {"campaign_id": campaign_id, "status": body.status}
