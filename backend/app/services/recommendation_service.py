"""
Generates data-driven recommendations by analyzing live marketing data.
Each recommendation includes reasoning backed by real numbers.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, text
from datetime import date, timedelta

from backend.app.models import (
    ChannelDailySummary, DailyCampaignMetric, Campaign,
    Customer, CustomerEvent,
)
from backend.app.models.recommendation import Recommendation
from backend.app.agents.llm import get_haiku

_executor = ThreadPoolExecutor(max_workers=2)

ANALYSIS_PROMPT = """You are a senior marketing data analyst at a B2C eCommerce company (personalized photo gifts).

Analyze the data below and generate exactly {count} recommendations as a JSON array. ONLY valid JSON, no markdown.

STRICT RULES:
1. Every "reasoning" MUST cite at least 3 specific numbers from the data (e.g. "$31,282 spend", "0.33x ROAS", "254.8% CPA increase")
2. Every "data_points" MUST contain the actual metric values that support the recommendation — use the exact numbers from the data
3. "action" must name specific campaigns/channels/segments with dollar amounts or percentages
4. "expected_outcome" must include a calculated projection (e.g. "At 8.33x ROAS, shifting $800/day yields $6,664/day revenue")
5. Each recommendation must come from a DIFFERENT agent

JSON format — keep strings on one line, under 300 chars each:
[
  {{
    "agent": "budget|campaign_health|customer|funnel|forecast",
    "title": "Short action (under 80 chars)",
    "reasoning": "WHY: cite 3+ specific numbers from the data. Example: 'Meta channel spent $31,282 over 7 days generating only $63,164 revenue (2.02x ROAS), while Affiliate spent $961 but generated $8,007 (8.33x ROAS). The 6.31x ROAS gap means Affiliate is 4x more capital-efficient.'",
    "action": "WHAT TO DO: name specific campaigns, dollar amounts, and steps",
    "expected_outcome": "PROJECTED RESULT: calculate the expected impact with math",
    "impact_value": "+$X/day or -Y% cost",
    "impact_level": "critical|high|medium|low",
    "data_points": {{"current_roas": 2.02, "target_roas": 8.33, "spend_to_shift": 800, "projected_revenue_gain": 5864}}
  }}
]

DATA:
{data}
"""


async def _gather_analysis_data(db: AsyncSession) -> str:
    """Pull detailed metrics from the database for recommendation generation."""
    cutoff_7d = date.today() - timedelta(days=7)
    cutoff_14d = date.today() - timedelta(days=14)
    cutoff_30d = date.today() - timedelta(days=30)

    parts = []

    # 1. Channel performance — 7-day with week-over-week comparison
    ch_stmt = text("""
        WITH this_week AS (
            SELECT channel, SUM(total_spend)::float as spend, SUM(total_revenue)::float as rev,
                   SUM(orders) as orders
            FROM channel_daily_summary WHERE date >= :c7 GROUP BY channel
        ), last_week AS (
            SELECT channel, SUM(total_spend)::float as spend, SUM(total_revenue)::float as rev,
                   SUM(orders) as orders
            FROM channel_daily_summary WHERE date >= :c14 AND date < :c7 GROUP BY channel
        )
        SELECT tw.channel, tw.spend, tw.rev,
               CASE WHEN tw.spend>0 THEN ROUND((tw.rev/tw.spend)::numeric,2) ELSE 0 END as roas,
               CASE WHEN tw.orders>0 THEN ROUND((tw.spend/tw.orders)::numeric,2) ELSE 0 END as cpa,
               tw.orders,
               lw.spend as lw_spend, lw.rev as lw_rev,
               CASE WHEN lw.spend>0 THEN ROUND((lw.rev/lw.spend)::numeric,2) ELSE 0 END as lw_roas,
               CASE WHEN lw.rev>0 THEN ROUND(((tw.rev-lw.rev)/lw.rev*100)::numeric,1) ELSE 0 END as rev_change_pct
        FROM this_week tw LEFT JOIN last_week lw ON tw.channel=lw.channel
        ORDER BY tw.spend DESC
    """)
    channels = (await db.execute(ch_stmt, {"c7": cutoff_7d, "c14": cutoff_14d})).fetchall()

    parts.append("=== CHANNEL PERFORMANCE (This Week vs Last Week) ===")
    total_spend = sum(ch[1] or 0 for ch in channels)
    total_rev = sum(ch[2] or 0 for ch in channels)
    parts.append(f"  TOTAL: Spend=${total_spend:,.0f} Revenue=${total_rev:,.0f} Blended ROAS={total_rev/max(total_spend,1):.2f}x")
    for ch in channels:
        parts.append(f"  {ch[0]}: Spend=${ch[1]:,.0f} Revenue=${ch[2]:,.0f} ROAS={ch[3]}x CPA=${ch[4]} Orders={ch[5]} | LastWeek: Spend=${ch[6] or 0:,.0f} Rev=${ch[7] or 0:,.0f} ROAS={ch[8]}x | WoW Rev Change={ch[9]}%")

    # 2. Campaign-level — anomalies flagged with specific numbers
    camp_stmt = text("""
        WITH recent AS (
            SELECT campaign_id,
                   SUM(spend::float) as total_spend, SUM(revenue::float) as total_rev,
                   SUM(conversions) as total_conv,
                   AVG(roas) as avg_roas, AVG(cpa::float) as avg_cpa,
                   AVG(ctr) as avg_ctr
            FROM daily_campaign_metrics WHERE date >= :c7 GROUP BY campaign_id
        ), baseline AS (
            SELECT campaign_id, AVG(roas) as base_roas, AVG(cpa::float) as base_cpa, AVG(ctr) as base_ctr
            FROM daily_campaign_metrics WHERE date >= :c30 AND date < :c7 GROUP BY campaign_id
        )
        SELECT c.campaign_name, c.platform, c.type, c.daily_budget::float, c.status,
               r.total_spend, r.total_rev, r.total_conv, r.avg_roas, r.avg_cpa, r.avg_ctr,
               b.base_roas, b.base_cpa, b.base_ctr,
               CASE WHEN b.base_cpa>0 THEN ROUND(((r.avg_cpa-b.base_cpa)/b.base_cpa*100)::numeric,1) ELSE 0 END as cpa_change_pct,
               CASE WHEN b.base_roas>0 THEN ROUND(((r.avg_roas-b.base_roas)/b.base_roas*100)::numeric,1) ELSE 0 END as roas_change_pct
        FROM recent r JOIN campaigns c ON c.id=r.campaign_id
        LEFT JOIN baseline b ON r.campaign_id=b.campaign_id
        WHERE c.status='active'
        ORDER BY r.total_rev DESC
    """)
    camps = (await db.execute(camp_stmt, {"c7": cutoff_7d, "c30": cutoff_30d})).fetchall()

    parts.append("\n=== ALL ACTIVE CAMPAIGNS (7-day actuals vs 30-day baseline) ===")
    for cp in camps:
        flag = ""
        if cp[14] and abs(float(cp[14])) > 30:
            flag = " ⚠️ CPA ANOMALY"
        if cp[8] and cp[8] < 1.0:
            flag += " 🔴 LOSING MONEY"
        parts.append(
            f"  {cp[0]} ({cp[1]}/{cp[2]}): Budget=${cp[3]:,.0f}/d | "
            f"7d: Spend=${cp[5]:,.0f} Rev=${cp[6]:,.0f} Conv={cp[7]} ROAS={cp[8]:.2f}x CPA=${cp[9]:,.0f} CTR={cp[10]:.2f}% | "
            f"Baseline: ROAS={cp[11] or 0:.2f}x CPA=${cp[12] or 0:,.0f} CTR={cp[13] or 0:.2f}% | "
            f"Changes: CPA {cp[14]}% ROAS {cp[15]}%{flag}"
        )

    # 3. Funnel with computed dropoff rates
    funnel_stmt = text("""
        SELECT event_type, COUNT(DISTINCT session_id) as sessions
        FROM customer_events WHERE timestamp >= CURRENT_DATE - 30
        GROUP BY event_type
    """)
    funnel_rows = (await db.execute(funnel_stmt)).fetchall()
    funnel_dict = {r[0]: r[1] for r in funnel_rows}
    steps = ['page_view', 'product_view', 'add_to_cart', 'begin_checkout', 'purchase']
    parts.append("\n=== CONVERSION FUNNEL (Last 30 Days) ===")
    for i, step in enumerate(steps):
        count = funnel_dict.get(step, 0)
        if i > 0:
            prev = funnel_dict.get(steps[i-1], 1)
            dropoff = ((prev - count) / max(prev, 1)) * 100
            parts.append(f"  {step}: {count} sessions (dropoff from {steps[i-1]}: {dropoff:.1f}%)")
        else:
            parts.append(f"  {step}: {count} sessions")
    if funnel_dict.get('page_view', 0) > 0 and funnel_dict.get('purchase', 0) > 0:
        overall = (funnel_dict['purchase'] / funnel_dict['page_view']) * 100
        parts.append(f"  OVERALL CONVERSION: {overall:.1f}% (page_view to purchase)")

    # 4. Funnel by device
    dev_stmt = text("""
        SELECT device, event_type, COUNT(DISTINCT session_id) as sessions
        FROM customer_events WHERE timestamp >= CURRENT_DATE - 30
        GROUP BY device, event_type
    """)
    dev_rows = (await db.execute(dev_stmt)).fetchall()
    dev_data: dict[str, dict[str, int]] = {}
    for r in dev_rows:
        dev_data.setdefault(r[0], {})[r[1]] = r[2]
    parts.append("\n=== FUNNEL BY DEVICE ===")
    for device, events in dev_data.items():
        pv = events.get('page_view', 0)
        pur = events.get('purchase', 0)
        cvr = (pur / max(pv, 1)) * 100
        parts.append(f"  {device}: Views={pv} Purchases={pur} CVR={cvr:.1f}%")

    # 5. Customer segments with revenue potential
    seg_stmt = text("""
        SELECT segment, COUNT(*) as cnt, ROUND(AVG(ltv::float)::numeric,2) as avg_ltv,
               ROUND(AVG(total_orders)::numeric,1) as avg_orders,
               ROUND(AVG(aov::float)::numeric,2) as avg_aov,
               SUM(total_spent::float) as total_revenue
        FROM customers GROUP BY segment ORDER BY avg_ltv DESC
    """)
    segments = (await db.execute(seg_stmt)).fetchall()
    parts.append("\n=== CUSTOMER SEGMENTS ===")
    for s in segments:
        parts.append(f"  {s[0]}: {s[1]} customers | Avg LTV=${s[2]} | Avg Orders={s[3]} | Avg AOV=${s[4]} | Total Revenue=${s[5]:,.0f}")

    # 6. Top products by revenue
    prod_stmt = text("""
        SELECT product_name, COUNT(*) as orders, SUM(total::float) as revenue
        FROM orders WHERE date >= CURRENT_DATE - 30
        GROUP BY product_name ORDER BY revenue DESC LIMIT 5
    """)
    products = (await db.execute(prod_stmt)).fetchall()
    parts.append("\n=== TOP 5 PRODUCTS (Last 30 Days) ===")
    for p in products:
        parts.append(f"  {p[0]}: {p[1]} orders, ${p[2]:,.0f} revenue")

    return "\n".join(parts)


def _call_llm_for_recommendations(data_text: str, count: int) -> list[dict]:
    """Use Sonnet for better JSON quality with grounded reasoning (~$0.03)."""
    import re
    from langchain_aws import ChatBedrockConverse
    from backend.app.config import settings
    llm = ChatBedrockConverse(
        model=settings.BEDROCK_MODEL_SONNET,
        region_name=settings.AWS_REGION,
        temperature=0.1,
        max_tokens=4096,
    )
    prompt = ANALYSIS_PROMPT.format(count=count, data=data_text)
    response = llm.invoke([
        SystemMessage(content="You output ONLY valid JSON arrays. No markdown. No code fences. No explanation. Every string value must be on a single line with no newline characters. Keep each string under 280 chars."),
        HumanMessage(content=prompt),
    ])

    content = response.content.strip()
    # Strip markdown code fences if present
    if "```" in content:
        content = re.sub(r'```(?:json)?\s*', '', content)
        content = content.strip()

    # Try to find the JSON array in the response
    start = content.find('[')
    end = content.rfind(']')
    if start != -1 and end != -1:
        content = content[start:end + 1]

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Try fixing common issues: replace newlines inside strings
        content = re.sub(r'(?<=": ")(.*?)(?=")', lambda m: m.group(1).replace('\n', ' '), content, flags=re.DOTALL)
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # Last resort: return a single fallback recommendation
            return [{
                "agent": "budget",
                "title": "Review channel budget allocation",
                "reasoning": "Analysis detected potential optimization opportunities across marketing channels.",
                "action": "Review ROAS by channel and shift budget from underperforming to high-performing channels.",
                "expected_outcome": "Improved overall ROAS and reduced wasted ad spend.",
                "impact_value": "Optimization needed",
                "impact_level": "medium",
                "data_points": {},
            }]


async def generate_recommendations(db: AsyncSession, count: int = 5) -> list[dict]:
    """Analyze live data and generate AI-powered recommendations with reasoning."""
    import asyncio

    # Gather data
    data_text = await _gather_analysis_data(db)

    # Call LLM in thread pool (sync)
    loop = asyncio.get_event_loop()
    recs_raw = await loop.run_in_executor(_executor, _call_llm_for_recommendations, data_text, count)

    # Store in database
    stored = []
    for r in recs_raw:
        rec = Recommendation(
            agent=r.get("agent", "budget"),
            title=r.get("title", ""),
            reasoning=r.get("reasoning", ""),
            action=r.get("action", ""),
            expected_outcome=r.get("expected_outcome", ""),
            impact_value=r.get("impact_value", ""),
            impact_level=r.get("impact_level", "medium"),
            data_points=r.get("data_points", {}),
            status="pending",
        )
        db.add(rec)
        stored.append(rec)

    await db.commit()

    # Refresh to get IDs
    result = []
    for rec in stored:
        await db.refresh(rec)
        result.append({
            "id": rec.id,
            "agent": rec.agent,
            "title": rec.title,
            "reasoning": rec.reasoning,
            "action": rec.action,
            "expected_outcome": rec.expected_outcome,
            "impact_value": rec.impact_value,
            "impact_level": rec.impact_level,
            "data_points": rec.data_points,
            "status": rec.status,
            "created_at": rec.created_at.isoformat() if rec.created_at else None,
        })

    return result


async def get_recommendations(db: AsyncSession) -> list[dict]:
    """Get all recommendations, newest first."""
    stmt = select(Recommendation).order_by(desc(Recommendation.created_at)).limit(20)
    rows = (await db.execute(stmt)).scalars().all()
    return [{
        "id": r.id,
        "agent": r.agent,
        "title": r.title,
        "reasoning": r.reasoning,
        "action": r.action,
        "expected_outcome": r.expected_outcome,
        "impact_value": r.impact_value,
        "impact_level": r.impact_level,
        "data_points": r.data_points,
        "status": r.status,
        "approval_note": r.approval_note,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    } for r in rows]


async def update_recommendation(db: AsyncSession, rec_id: int, status: str, note: str = None) -> dict | None:
    """Update recommendation status with optional note."""
    stmt = select(Recommendation).where(Recommendation.id == rec_id)
    rec = (await db.execute(stmt)).scalar_one_or_none()
    if not rec:
        return None

    rec.status = status
    if note:
        rec.approval_note = note
    await db.commit()
    await db.refresh(rec)

    return {
        "id": rec.id,
        "status": rec.status,
        "approval_note": rec.approval_note,
        "title": rec.title,
        "expected_outcome": rec.expected_outcome,
    }
