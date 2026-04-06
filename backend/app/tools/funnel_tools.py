from langchain_core.tools import tool
import psycopg2

DB_URL = "postgresql://abhis_m3@localhost:5432/marketing_intelligence"

# Ordered funnel steps from top to bottom
FUNNEL_STEPS = ["page_view", "product_view", "add_to_cart", "checkout_start", "purchase"]


def _query(sql, params=None):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    conn.close()
    return cols, rows


@tool
def get_funnel_steps(days: int = 30) -> str:
    """Get funnel step counts and drop-off rates for the last N days."""
    cols, rows = _query(
        """
        SELECT event_type, COUNT(DISTINCT session_id) AS sessions
        FROM customer_events
        WHERE timestamp >= CURRENT_DATE - %s
          AND event_type IN ('page_view', 'product_view', 'add_to_cart',
                             'checkout_start', 'purchase')
        GROUP BY event_type
        """,
        (days,),
    )
    if not rows:
        return f"No funnel data found for the last {days} days."

    counts = {r[0]: r[1] for r in rows}

    result = f"Funnel Analysis (last {days} days):\n"
    result += "Step | Sessions | Drop-off | Drop-off %\n"

    prev_count = None
    for step in FUNNEL_STEPS:
        count = counts.get(step, 0)
        if prev_count is not None and prev_count > 0:
            dropoff = prev_count - count
            dropoff_pct = (dropoff / prev_count) * 100
            result += f"{step} | {count:,} | -{dropoff:,} | {dropoff_pct:.1f}%\n"
        else:
            result += f"{step} | {count:,} | - | -\n"
        prev_count = count

    # Overall conversion rate
    top = counts.get(FUNNEL_STEPS[0], 0)
    bottom = counts.get(FUNNEL_STEPS[-1], 0)
    if top > 0:
        result += f"\nOverall Conversion Rate: {(bottom / top) * 100:.2f}% ({bottom:,} / {top:,})"

    return result


@tool
def get_funnel_by_dimension(dimension: str = "device", days: int = 30) -> str:
    """Get funnel breakdown by device or source for the last N days."""
    if dimension not in ("device", "source"):
        return "Invalid dimension. Use 'device' or 'source'."

    cols, rows = _query(
        f"""
        SELECT {dimension}, event_type, COUNT(DISTINCT session_id) AS sessions
        FROM customer_events
        WHERE timestamp >= CURRENT_DATE - %s
          AND event_type IN ('page_view', 'product_view', 'add_to_cart',
                             'checkout_start', 'purchase')
          AND {dimension} IS NOT NULL
        GROUP BY {dimension}, event_type
        ORDER BY {dimension}, sessions DESC
        """,
        (days,),
    )
    if not rows:
        return f"No funnel data found by {dimension} for the last {days} days."

    # Group by dimension value
    from collections import defaultdict
    data = defaultdict(dict)
    for r in rows:
        data[r[0]][r[1]] = r[2]

    result = f"Funnel by {dimension.title()} (last {days} days):\n\n"

    for dim_val, step_counts in sorted(data.items()):
        result += f"--- {dim_val} ---\n"
        result += "Step | Sessions | Conv. Rate from Top\n"
        top = step_counts.get(FUNNEL_STEPS[0], 0)
        for step in FUNNEL_STEPS:
            count = step_counts.get(step, 0)
            if top > 0:
                conv = (count / top) * 100
                result += f"{step} | {count:,} | {conv:.1f}%\n"
            else:
                result += f"{step} | {count:,} | -\n"
        result += "\n"

    return result


@tool
def get_dropoff_details(step: str = "add_to_cart", days: int = 30) -> str:
    """Analyze sessions that dropped off at a specific funnel step. Shows source and device breakdown."""
    if step not in FUNNEL_STEPS:
        return f"Invalid step '{step}'. Valid steps: {', '.join(FUNNEL_STEPS)}"

    step_idx = FUNNEL_STEPS.index(step)
    if step_idx >= len(FUNNEL_STEPS) - 1:
        return f"Cannot analyze drop-off at '{step}' because it is the final funnel step."

    next_step = FUNNEL_STEPS[step_idx + 1]

    # Find sessions that reached `step` but NOT `next_step`
    cols, rows = _query(
        """
        WITH reached AS (
            SELECT DISTINCT session_id
            FROM customer_events
            WHERE timestamp >= CURRENT_DATE - %s AND event_type = %s
        ),
        continued AS (
            SELECT DISTINCT session_id
            FROM customer_events
            WHERE timestamp >= CURRENT_DATE - %s AND event_type = %s
        ),
        dropped AS (
            SELECT session_id FROM reached
            EXCEPT
            SELECT session_id FROM continued
        )
        SELECT
            ce.source,
            ce.device,
            COUNT(DISTINCT ce.session_id) AS dropped_sessions
        FROM customer_events ce
        JOIN dropped d ON ce.session_id = d.session_id
        WHERE ce.event_type = %s AND ce.timestamp >= CURRENT_DATE - %s
        GROUP BY ce.source, ce.device
        ORDER BY dropped_sessions DESC
        """,
        (days, step, days, next_step, step, days),
    )

    # Also get total counts for context
    _, totals = _query(
        """
        SELECT
            (SELECT COUNT(DISTINCT session_id) FROM customer_events
             WHERE timestamp >= CURRENT_DATE - %s AND event_type = %s) AS reached,
            (SELECT COUNT(DISTINCT session_id) FROM customer_events
             WHERE timestamp >= CURRENT_DATE - %s AND event_type = %s) AS continued
        """,
        (days, step, days, next_step),
    )

    reached_count = totals[0][0] if totals else 0
    continued_count = totals[0][1] if totals else 0
    dropped_count = reached_count - continued_count

    if dropped_count <= 0:
        return f"No drop-off detected at '{step}' in the last {days} days."

    drop_rate = (dropped_count / reached_count * 100) if reached_count > 0 else 0

    result = (
        f"Drop-off Analysis: {step} -> {next_step} (last {days} days)\n"
        f"  Reached '{step}': {reached_count:,}\n"
        f"  Continued to '{next_step}': {continued_count:,}\n"
        f"  Dropped off: {dropped_count:,} ({drop_rate:.1f}%)\n\n"
        "Breakdown by Source & Device:\n"
        "Source | Device | Dropped Sessions\n"
    )
    for r in rows:
        source = r[0] or "unknown"
        device = r[1] or "unknown"
        result += f"{source} | {device} | {r[2]:,}\n"

    return result
