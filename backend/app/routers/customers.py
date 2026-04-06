"""
Customer Intelligence Router
=============================

Provides customer segmentation analytics and individual customer
profiles used by the dashboard's "Customers" section.

**Customer segments:**

| Segment | Definition |
|---|---|
| `gift_buyer` | Purchased only during gifting-heavy periods (e.g., holidays, Valentine's Day). Typically buys for others, not themselves. |
| `loyal_repeater` | 3+ orders with an average order gap < 90 days. High lifetime value, low acquisition cost on repeat purchases. |
| `new_single` | Exactly 1 order placed within the last 90 days. Still in the early relationship stage -- prime target for welcome/nurture flows. |
| `holiday_one_time` | Single purchase made during a holiday promotional window (BFCM, Christmas). Low likelihood of organic repeat without re-engagement. |
| `lapsed` | Previously active customer with no order in the last 180 days. Candidate for win-back campaigns. |

**Key metrics explained:**

- **LTV** (Lifetime Value) -- total revenue attributed to a customer
  across all their orders.  Computed as ``SUM(order_total)`` from the
  orders table.
- **AOV** (Average Order Value) -- ``LTV / order_count``.  Useful for
  sizing discount offers (e.g., "spend $X more" thresholds).
"""

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.services import customer_service

router = APIRouter(prefix="/api/customers", tags=["Customer Intelligence"])


@router.get(
    "/segments",
    summary="List customer segments with aggregate metrics",
    description="""
Return one row per customer segment with aggregate statistics.

**Returned fields per segment:**

| Field | Description |
|---|---|
| `segment` | Segment key (gift_buyer, loyal_repeater, new_single, holiday_one_time, lapsed) |
| `customer_count` | Number of customers in the segment |
| `total_revenue` | Combined LTV of all customers in the segment (USD) |
| `avg_ltv` | Average Lifetime Value per customer in the segment (USD) |
| `avg_aov` | Average Order Value across the segment (USD) |
| `avg_order_count` | Mean number of orders per customer |

**Data source:** Derived from the customers and orders tables. Segment
assignment is recomputed nightly by the segmentation pipeline.

**Use cases:** Segment size comparison bar charts, identifying
high-value segments for targeted campaigns, monitoring segment
migration over time (e.g., new_single graduating to loyal_repeater).
    """,
)
async def get_segments(db: AsyncSession = Depends(get_db)):
    return await customer_service.get_segments(db)


@router.get(
    "/{customer_id}",
    summary="Get individual customer profile",
    description="""
Retrieve the full profile for a single customer, including their
segment assignment, lifetime metrics, and order history.

**Response includes:**

- **Demographics** -- name, email, location, first/last order dates.
- **Segment** -- current segment label and the date it was last
  evaluated.
- **Lifetime metrics** -- LTV (total revenue), AOV (average order
  value), total order count, days since last purchase.
- **Order history** -- list of individual orders with date, total, items
  purchased, and attributed channel.

**Data source:** customers table joined with orders.

**Use cases:** Customer detail drawer in the dashboard, support look-up,
verifying segment assignment logic.
    """,
)
async def get_customer(
    customer_id: int = Path(
        ...,
        description="Unique internal ID of the customer to retrieve.",
    ),
    db: AsyncSession = Depends(get_db),
):
    result = await customer_service.get_customer_detail(db, customer_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return result
