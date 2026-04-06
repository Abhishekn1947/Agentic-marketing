"""
Channel Analytics Router
========================

Provides aggregated marketing-channel performance data so the dashboard
can compare acquisition efficiency across all traffic sources.

**Supported channels:**

| Channel | Data source |
|---|---|
| **Google** | Google Ads API -- paid search, shopping, display, video |
| **Meta** | Meta Marketing API -- Facebook & Instagram paid campaigns |
| **Email** | Klaviyo API -- campaign sends, opens, clicks, placed-order events |
| **Affiliate** | Affiliate network post-back / server-to-server events |
| **Direct** | Sessions with no attributed source (type-in, bookmark) |

**Key metrics explained:**

- **ROAS** (Return on Ad Spend) -- revenue / spend. A ROAS of 4.0 means
  every $1 spent returns $4 in revenue.  Only meaningful for paid
  channels (Google, Meta).
- **CPA** (Cost Per Acquisition) -- spend / conversions. Lower is
  better; represents the average cost to acquire one converting
  customer.
- **CVR** (Conversion Rate) -- conversions / sessions. Indicates how
  effectively a channel turns visitors into buyers.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.services import channel_service

router = APIRouter(prefix="/api/channels", tags=["Channel Analytics"])


@router.get(
    "/summary",
    summary="Channel performance summary",
    description="""
Return one row per marketing channel with aggregated performance
metrics over the requested look-back window.

**Returned fields per channel:**

| Field | Description |
|---|---|
| `channel` | Channel name (google, meta, email, affiliate, direct) |
| `sessions` | Total sessions attributed to this channel |
| `conversions` | Number of purchase conversions |
| `revenue` | Total attributed revenue in USD |
| `spend` | Total media spend in USD (0 for organic/direct) |
| `roas` | Return on Ad Spend (revenue / spend) |
| `cpa` | Cost Per Acquisition (spend / conversions) |
| `cvr` | Conversion rate (conversions / sessions) |

**Data source:** Aggregated from orders, campaign spend, and session
attribution tables.

**Use cases:** Channel mix pie charts, budget re-allocation decisions,
identifying the most cost-efficient acquisition channel.
    """,
)
async def get_channel_summary(
    days: int = Query(
        30,
        description="Look-back window in days. The summary is computed over the last N days from today. Common values: 7, 14, 30, 90.",
    ),
    db: AsyncSession = Depends(get_db),
):
    return await channel_service.get_channel_summary(db, days)


@router.get(
    "/timeseries",
    summary="Channel performance time-series",
    description="""
Return daily metric values for every marketing channel over the
requested look-back window.  Each data point contains the same metrics
as the summary endpoint but broken out by date.

**Response structure:**

```json
[
  {
    "date": "2025-03-01",
    "channel": "google",
    "sessions": 1200,
    "conversions": 48,
    "revenue": 5760.00,
    "spend": 1440.00,
    "roas": 4.0,
    "cpa": 30.00
  },
  ...
]
```

**Data source:** Same attribution pipeline as `/summary`, but grouped by
date instead of rolled up.

**Use cases:** Stacked area charts showing channel contribution over
time, spotting day-over-day anomalies, correlating spend changes with
revenue shifts.
    """,
)
async def get_channel_timeseries(
    days: int = Query(
        30,
        description="Look-back window in days. Returns one data point per channel per day for the last N days. Common values: 7, 14, 30, 90.",
    ),
    db: AsyncSession = Depends(get_db),
):
    return await channel_service.get_channel_timeseries(db, days)
