"""
Conversion Funnel Router
=========================

Visualises the 5-step e-commerce conversion funnel built from the
``customer_events`` table (structurally equivalent to GA4 event data).

**Funnel steps (in order):**

1. **page_view** -- any page on the storefront was loaded.
2. **product_view** -- a product detail page (PDP) was viewed.
3. **add_to_cart** -- an item was added to the shopping cart.
4. **begin_checkout** -- the checkout flow was initiated.
5. **purchase** -- an order was successfully placed.

**Data source:** The ``customer_events`` table stores one row per event
with columns ``event_type``, ``customer_id``, ``session_id``,
``occurred_at``, and optional ``properties`` JSON.  Events are ingested
from the storefront's client-side tracking pixel and server-side
webhooks, mirroring the same schema as Google Analytics 4 events.

**Drop-off calculation:**

``dropoff_pct`` for step *N* is the percentage of users who completed
step *N-1* but did **not** reach step *N*:

    dropoff_pct = (prev_step_count - current_step_count) / prev_step_count * 100

A high ``dropoff_pct`` between ``add_to_cart`` and ``begin_checkout``,
for example, signals friction in the cart experience.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.services import funnel_service

router = APIRouter(prefix="/api/funnel", tags=["Conversion Funnel"])


@router.get(
    "/overview",
    summary="Funnel overview with step counts and drop-off rates",
    description="""
Return the full 5-step conversion funnel with user counts and
drop-off percentages for each transition.

**Returned fields per step:**

| Field | Description |
|---|---|
| `step` | Funnel step name (page_view, product_view, add_to_cart, begin_checkout, purchase) |
| `count` | Number of unique users/sessions that reached this step |
| `dropoff_pct` | Percentage of users lost between the previous step and this one. `null` for the first step (page_view) since there is no prior step. |
| `conversion_pct` | Cumulative conversion rate from the top of the funnel (page_view) to this step |

**Data source:** ``customer_events`` table, filtered to the requested
look-back window and de-duplicated by session.

**Use cases:** Funnel visualisation bar chart, identifying the biggest
conversion bottleneck, tracking funnel health over time after UX
changes.
    """,
)
async def get_funnel_overview(
    days: int = Query(
        30,
        description="Look-back window in days. Only events from the last N days are included in the funnel calculation. Common values: 7, 14, 30, 90.",
    ),
    db: AsyncSession = Depends(get_db),
):
    return await funnel_service.get_funnel_overview(db, days)


@router.get(
    "/breakdown",
    summary="Funnel breakdown by dimension",
    description="""
Return the same 5-step funnel data as the overview, but segmented by a
chosen dimension so users can compare conversion behaviour across
cohorts.

**Supported dimensions (``by`` parameter):**

| Value | Description |
|---|---|
| `device` | Desktop vs. mobile vs. tablet funnel comparison |
| `channel` | Funnel by acquisition channel (google, meta, email, affiliate, direct) |
| `segment` | Funnel by customer segment (gift_buyer, loyal_repeater, new_single, etc.) |

**Response structure:** A list of objects, each containing a ``dimension_value``
(e.g., "mobile") and a nested ``steps`` array identical in shape to the
overview endpoint.

**Data source:** ``customer_events`` table joined with session /
customer attributes for the chosen dimension.

**Use cases:** Identifying device-specific UX issues (e.g., high mobile
drop-off at checkout), comparing funnel efficiency across traffic
sources, understanding which customer segments convert most readily.
    """,
)
async def get_funnel_breakdown(
    by: str = Query(
        "device",
        description="Dimension to segment the funnel by. Accepted values: 'device', 'channel', 'segment'.",
    ),
    days: int = Query(
        30,
        description="Look-back window in days. Only events from the last N days are included. Common values: 7, 14, 30, 90.",
    ),
    db: AsyncSession = Depends(get_db),
):
    return await funnel_service.get_funnel_breakdown(db, by, days)
