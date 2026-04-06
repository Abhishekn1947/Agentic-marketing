from datetime import date, timedelta

from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import CustomerEvent

# Ordered funnel steps
FUNNEL_STEPS = ["page_view", "product_view", "add_to_cart", "begin_checkout", "purchase"]


async def get_funnel_overview(db: AsyncSession, days: int = 30) -> list[dict]:
    """Return funnel step counts with drop-off percentages for the last N days."""
    cutoff = date.today() - timedelta(days=days)

    stmt = (
        select(
            CustomerEvent.event_type,
            func.count(CustomerEvent.id).label("count"),
        )
        .where(
            CustomerEvent.timestamp >= cutoff,
            CustomerEvent.event_type.in_(FUNNEL_STEPS),
        )
        .group_by(CustomerEvent.event_type)
    )

    rows = (await db.execute(stmt)).all()
    counts_map = {row.event_type: row.count for row in rows}

    results = []
    for i, step in enumerate(FUNNEL_STEPS):
        count = counts_map.get(step, 0)
        if i == 0:
            dropoff_pct = 0.0
        else:
            prev_count = counts_map.get(FUNNEL_STEPS[i - 1], 0)
            dropoff_pct = (
                round((1 - count / prev_count) * 100, 1) if prev_count > 0 else 0.0
            )

        results.append({
            "step": step,
            "count": count,
            "dropoff_pct": dropoff_pct,
        })

    return results


async def get_funnel_breakdown(
    db: AsyncSession, dimension: str = "device", days: int = 30
) -> list[dict]:
    """Return funnel counts grouped by a dimension (device or source)."""
    cutoff = date.today() - timedelta(days=days)

    # Pick the grouping column
    if dimension == "source":
        group_col = CustomerEvent.source
    else:
        group_col = CustomerEvent.device

    # Build a pivot-style query: one column per funnel step
    step_columns = [
        func.sum(
            case((CustomerEvent.event_type == step, 1), else_=0)
        ).label(step)
        for step in FUNNEL_STEPS
    ]

    stmt = (
        select(group_col.label("dimension"), *step_columns)
        .where(
            CustomerEvent.timestamp >= cutoff,
            CustomerEvent.event_type.in_(FUNNEL_STEPS),
        )
        .group_by(group_col)
        .order_by(
            func.sum(
                case((CustomerEvent.event_type == "page_view", 1), else_=0)
            ).desc()
        )
    )

    rows = (await db.execute(stmt)).all()

    return [
        {
            "dimension": row.dimension,
            **{step: getattr(row, step, 0) for step in FUNNEL_STEPS},
        }
        for row in rows
    ]
