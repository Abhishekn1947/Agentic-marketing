from langchain_core.tools import tool
import psycopg2

DB_URL = "postgresql://abhis_m3@localhost:5432/marketing_intelligence"


def _execute(sql, params=None):
    """Execute a write query and return the number of affected rows."""
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    rowcount = cur.rowcount
    conn.commit()
    conn.close()
    return rowcount


def _query_one(sql, params=None):
    """Execute a read query and return a single row."""
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    row = cur.fetchone()
    cols = [d[0] for d in cur.description] if cur.description else []
    conn.close()
    return cols, row


@tool
def adjust_campaign_budget(campaign_id: int, new_daily_budget: float) -> str:
    """Adjust the daily budget for a campaign. Returns confirmation with old and new budget."""
    cols, row = _query_one(
        "SELECT campaign_name, daily_budget::float, status FROM campaigns WHERE id = %s",
        (campaign_id,),
    )
    if not row:
        return f"Campaign {campaign_id} not found."

    campaign_name, old_budget, status = row

    if status != "active":
        return (
            f"Campaign '{campaign_name}' (ID {campaign_id}) is currently '{status}'. "
            "Only active campaigns can have their budget adjusted."
        )

    if new_daily_budget <= 0:
        return "Budget must be greater than zero."

    affected = _execute(
        "UPDATE campaigns SET daily_budget = %s WHERE id = %s",
        (new_daily_budget, campaign_id),
    )
    if affected == 0:
        return f"Failed to update budget for campaign {campaign_id}."

    change_pct = ((new_daily_budget - old_budget) / old_budget * 100) if old_budget > 0 else 0
    direction = "increase" if new_daily_budget > old_budget else "decrease"
    return (
        f"Budget updated for '{campaign_name}' (ID {campaign_id}):\n"
        f"  Old budget: ${old_budget:,.2f}/day\n"
        f"  New budget: ${new_daily_budget:,.2f}/day\n"
        f"  Change: {direction} of {abs(change_pct):.1f}%"
    )


@tool
def pause_campaign(campaign_id: int) -> str:
    """Pause an active campaign. Returns confirmation."""
    cols, row = _query_one(
        "SELECT campaign_name, status FROM campaigns WHERE id = %s",
        (campaign_id,),
    )
    if not row:
        return f"Campaign {campaign_id} not found."

    campaign_name, status = row

    if status == "paused":
        return f"Campaign '{campaign_name}' (ID {campaign_id}) is already paused."

    if status != "active":
        return (
            f"Campaign '{campaign_name}' (ID {campaign_id}) has status '{status}' "
            "and cannot be paused. Only active campaigns can be paused."
        )

    affected = _execute(
        "UPDATE campaigns SET status = 'paused' WHERE id = %s",
        (campaign_id,),
    )
    if affected == 0:
        return f"Failed to pause campaign {campaign_id}."

    return f"Campaign '{campaign_name}' (ID {campaign_id}) has been paused successfully."


@tool
def resume_campaign(campaign_id: int) -> str:
    """Resume a paused campaign. Returns confirmation."""
    cols, row = _query_one(
        "SELECT campaign_name, status FROM campaigns WHERE id = %s",
        (campaign_id,),
    )
    if not row:
        return f"Campaign {campaign_id} not found."

    campaign_name, status = row

    if status == "active":
        return f"Campaign '{campaign_name}' (ID {campaign_id}) is already active."

    if status != "paused":
        return (
            f"Campaign '{campaign_name}' (ID {campaign_id}) has status '{status}' "
            "and cannot be resumed. Only paused campaigns can be resumed."
        )

    affected = _execute(
        "UPDATE campaigns SET status = 'active' WHERE id = %s",
        (campaign_id,),
    )
    if affected == 0:
        return f"Failed to resume campaign {campaign_id}."

    return f"Campaign '{campaign_name}' (ID {campaign_id}) has been resumed and is now active."
