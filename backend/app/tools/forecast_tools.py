from langchain_core.tools import tool
import psycopg2

DB_URL = "postgresql://abhis_m3@localhost:5432/marketing_intelligence"


def _query(sql, params=None):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    conn.close()
    return cols, rows


@tool
def get_historical_seasonal_data(months_back: int = 12) -> str:
    """Get monthly revenue and order totals for trend analysis."""
    cols, rows = _query(
        """
        SELECT DATE_TRUNC('month', date)::date AS month,
               SUM(total_revenue)::float AS revenue,
               SUM(total_spend)::float AS spend,
               SUM(orders) AS orders,
               CASE WHEN SUM(total_spend) > 0
                    THEN ROUND((SUM(total_revenue) / SUM(total_spend))::numeric, 2)
                    ELSE 0 END AS roas,
               CASE WHEN SUM(orders) > 0
                    THEN ROUND((SUM(total_revenue) / SUM(orders))::numeric, 2)
                    ELSE 0 END AS aov
        FROM channel_daily_summary
        WHERE date >= CURRENT_DATE - INTERVAL '%s months'
        GROUP BY DATE_TRUNC('month', date)
        ORDER BY month
        """,
        (months_back,),
    )
    if not rows:
        return f"No historical data found for the last {months_back} months."

    result = f"Monthly Performance (last {months_back} months):\n"
    result += "Month | Revenue | Spend | Orders | ROAS | AOV\n"

    prev_revenue = None
    for r in rows:
        mom = ""
        if prev_revenue is not None and prev_revenue > 0:
            change = ((r[1] - prev_revenue) / prev_revenue) * 100
            mom = f" ({change:+.1f}% MoM)"
        result += (
            f"{r[0].strftime('%Y-%m')} | ${r[1]:,.2f}{mom} | ${r[2]:,.2f} | "
            f"{r[3]:,} | {r[4]}x | ${r[5]}\n"
        )
        prev_revenue = r[1]

    return result


@tool
def get_seasonal_comparison(month: int) -> str:
    """Compare a specific month's performance across available years."""
    if month < 1 or month > 12:
        return "Invalid month. Please provide a value between 1 and 12."

    cols, rows = _query(
        """
        SELECT EXTRACT(YEAR FROM date)::int AS year,
               SUM(total_revenue)::float AS revenue,
               SUM(total_spend)::float AS spend,
               SUM(orders) AS orders,
               CASE WHEN SUM(total_spend) > 0
                    THEN ROUND((SUM(total_revenue) / SUM(total_spend))::numeric, 2)
                    ELSE 0 END AS roas,
               SUM(new_customers) AS new_customers,
               SUM(returning_customers) AS returning_customers
        FROM channel_daily_summary
        WHERE EXTRACT(MONTH FROM date) = %s
        GROUP BY EXTRACT(YEAR FROM date)
        ORDER BY year
        """,
        (month,),
    )
    if not rows:
        return f"No data found for month {month}."

    import calendar
    month_name = calendar.month_name[month]

    result = f"Year-over-Year Comparison for {month_name}:\n"
    result += "Year | Revenue | Spend | Orders | ROAS | New Cust. | Return Cust.\n"

    prev_revenue = None
    for r in rows:
        yoy = ""
        if prev_revenue is not None and prev_revenue > 0:
            change = ((r[1] - prev_revenue) / prev_revenue) * 100
            yoy = f" ({change:+.1f}% YoY)"
        result += (
            f"{r[0]} | ${r[1]:,.2f}{yoy} | ${r[2]:,.2f} | "
            f"{r[3]:,} | {r[4]}x | {r[5]:,} | {r[6]:,}\n"
        )
        prev_revenue = r[1]

    return result


@tool
def get_channel_growth_trends(days: int = 90) -> str:
    """Get weekly revenue trends by channel for the last N days to identify growth/decline."""
    cols, rows = _query(
        """
        SELECT channel,
               DATE_TRUNC('week', date)::date AS week,
               SUM(total_revenue)::float AS revenue,
               SUM(total_spend)::float AS spend,
               SUM(orders) AS orders,
               CASE WHEN SUM(total_spend) > 0
                    THEN ROUND((SUM(total_revenue) / SUM(total_spend))::numeric, 2)
                    ELSE 0 END AS roas
        FROM channel_daily_summary
        WHERE date >= CURRENT_DATE - %s
        GROUP BY channel, DATE_TRUNC('week', date)
        ORDER BY channel, week
        """,
        (days,),
    )
    if not rows:
        return f"No channel trend data found for the last {days} days."

    # Group by channel
    from collections import defaultdict
    channel_data = defaultdict(list)
    for r in rows:
        channel_data[r[0]].append(r)

    result = f"Channel Weekly Trends (last {days} days):\n\n"

    for channel, weeks in sorted(channel_data.items()):
        result += f"--- {channel} ---\n"
        result += "Week | Revenue | Spend | Orders | ROAS | WoW Change\n"

        prev_rev = None
        for w in weeks:
            wow = ""
            if prev_rev is not None and prev_rev > 0:
                change = ((w[2] - prev_rev) / prev_rev) * 100
                wow = f"{change:+.1f}%"
            result += (
                f"{w[1]} | ${w[2]:,.2f} | ${w[3]:,.2f} | "
                f"{w[4]:,} | {w[5]}x | {wow}\n"
            )
            prev_rev = w[2]

        # Overall trend for channel
        if len(weeks) >= 2:
            first_rev = weeks[0][2]
            last_rev = weeks[-1][2]
            if first_rev > 0:
                total_change = ((last_rev - first_rev) / first_rev) * 100
                trend = "Growing" if total_change > 5 else "Declining" if total_change < -5 else "Stable"
                result += f"Trend: {trend} ({total_change:+.1f}% over period)\n"
        result += "\n"

    return result
