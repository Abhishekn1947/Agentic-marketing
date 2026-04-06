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
def query_channel_summary(days: int = 7) -> str:
    """Get channel-level performance summary (spend, revenue, ROAS, CPA, orders) for the last N days."""
    cols, rows = _query("""
        SELECT channel,
               SUM(total_spend)::float AS spend,
               SUM(total_revenue)::float AS revenue,
               CASE WHEN SUM(total_spend) > 0
                    THEN ROUND((SUM(total_revenue) / SUM(total_spend))::numeric, 2)
                    ELSE 0 END AS roas,
               CASE WHEN SUM(orders) > 0
                    THEN ROUND((SUM(total_spend) / SUM(orders))::numeric, 2)
                    ELSE 0 END AS cpa,
               SUM(orders) AS orders
        FROM channel_daily_summary
        WHERE date >= CURRENT_DATE - %s
        GROUP BY channel
        ORDER BY spend DESC
    """, (days,))
    if not rows:
        return "No channel data found."
    result = "Channel | Spend | Revenue | ROAS | CPA | Orders\n"
    for r in rows:
        result += f"{r[0]} | ${r[1]:,.2f} | ${r[2]:,.2f} | {r[3]}x | ${r[4]} | {r[5]}\n"
    return result


@tool
def query_campaign_metrics(campaign_id: int, days: int = 7) -> str:
    """Get daily performance metrics for a specific campaign over the last N days."""
    cols, rows = _query("""
        SELECT date, spend::float, revenue::float, roas, cpa::float,
               conversions, ctr, impressions, clicks
        FROM daily_campaign_metrics
        WHERE campaign_id = %s AND date >= CURRENT_DATE - %s
        ORDER BY date DESC
    """, (campaign_id, days))
    if not rows:
        return f"No metrics found for campaign {campaign_id}."
    result = (
        f"Metrics for campaign {campaign_id} (last {days} days):\n"
        "Date | Spend | Revenue | ROAS | CPA | Conv | CTR | Impr | Clicks\n"
    )
    for r in rows:
        result += (
            f"{r[0]} | ${r[1]:.2f} | ${r[2]:.2f} | {r[3]:.2f}x | "
            f"${r[4]:.2f} | {r[5]} | {r[6]:.2f}% | {r[7]} | {r[8]}\n"
        )
    return result


@tool
def query_all_campaigns_performance(days: int = 7) -> str:
    """Get aggregated performance for all active campaigns over the last N days. Use this to compare campaigns."""
    cols, rows = _query("""
        SELECT c.id, c.campaign_name, c.platform, c.type, c.daily_budget::float,
               COALESCE(SUM(m.spend), 0)::float AS total_spend,
               COALESCE(SUM(m.revenue), 0)::float AS total_revenue,
               CASE WHEN SUM(m.spend) > 0
                    THEN ROUND((SUM(m.revenue) / SUM(m.spend))::numeric, 2)
                    ELSE 0 END AS roas,
               CASE WHEN SUM(m.conversions) > 0
                    THEN ROUND((SUM(m.spend) / SUM(m.conversions))::numeric, 2)
                    ELSE 0 END AS cpa,
               COALESCE(SUM(m.conversions), 0) AS conversions
        FROM campaigns c
        LEFT JOIN daily_campaign_metrics m
            ON c.id = m.campaign_id AND m.date >= CURRENT_DATE - %s
        WHERE c.status = 'active'
        GROUP BY c.id, c.campaign_name, c.platform, c.type, c.daily_budget
        ORDER BY total_revenue DESC
    """, (days,))
    if not rows:
        return "No active campaigns found."
    result = "ID | Campaign | Platform | Type | Budget | Spend | Revenue | ROAS | CPA | Conv\n"
    for r in rows:
        result += (
            f"{r[0]} | {r[1]} | {r[2]} | {r[3]} | ${r[4]:.0f} | "
            f"${r[5]:,.2f} | ${r[6]:,.2f} | {r[7]}x | ${r[8]} | {r[9]}\n"
        )
    return result


@tool
def detect_anomalies(days: int = 7) -> str:
    """Compare recent campaign metrics against 30-day averages to detect anomalies (CPA spikes, CTR drops, ROAS drops)."""
    cols, rows = _query("""
        WITH recent AS (
            SELECT campaign_id,
                   AVG(cpa::float) AS recent_cpa,
                   AVG(ctr) AS recent_ctr,
                   AVG(roas) AS recent_roas,
                   AVG(spend::float) AS recent_spend
            FROM daily_campaign_metrics
            WHERE date >= CURRENT_DATE - %s
            GROUP BY campaign_id
        ),
        baseline AS (
            SELECT campaign_id,
                   AVG(cpa::float) AS base_cpa,
                   AVG(ctr) AS base_ctr,
                   AVG(roas) AS base_roas
            FROM daily_campaign_metrics
            WHERE date >= CURRENT_DATE - 30 AND date < CURRENT_DATE - %s
            GROUP BY campaign_id
        )
        SELECT c.campaign_name, c.platform,
               r.recent_cpa, b.base_cpa,
               CASE WHEN b.base_cpa > 0
                    THEN ROUND(((r.recent_cpa - b.base_cpa) / b.base_cpa * 100)::numeric, 1)
                    ELSE 0 END AS cpa_change_pct,
               r.recent_ctr, b.base_ctr,
               r.recent_roas, b.base_roas,
               r.recent_spend
        FROM recent r
        JOIN baseline b ON r.campaign_id = b.campaign_id
        JOIN campaigns c ON c.id = r.campaign_id
        WHERE ABS((r.recent_cpa - b.base_cpa) / NULLIF(b.base_cpa, 0) * 100) > 20
           OR ABS((r.recent_roas - b.base_roas) / NULLIF(b.base_roas, 0) * 100) > 20
        ORDER BY ABS((r.recent_cpa - b.base_cpa) / NULLIF(b.base_cpa, 0) * 100) DESC
    """, (days, days))
    if not rows:
        return f"No significant anomalies detected in the last {days} days."
    result = (
        "ANOMALIES DETECTED:\n"
        "Campaign | Platform | Recent CPA | Baseline CPA | Change% | "
        "Recent CTR | Base CTR | Recent ROAS | Base ROAS\n"
    )
    for r in rows:
        result += (
            f"{r[0]} | {r[1]} | ${r[2]:.2f} | ${r[3]:.2f} | {r[4]}% | "
            f"{r[5]:.2f}% | {r[6]:.2f}% | {r[7]:.2f}x | {r[8]:.2f}x\n"
        )
    return result
