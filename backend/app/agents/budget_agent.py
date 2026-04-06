"""Budget Optimization Agent -- analyzes ROAS across channels/campaigns and recommends reallocations."""
from langgraph.prebuilt import create_react_agent
from backend.app.agents.llm import get_haiku
from backend.app.tools.analytics_tools import (
    query_channel_summary,
    query_campaign_metrics,
    query_all_campaigns_performance,
)
from backend.app.tools.campaign_tools import adjust_campaign_budget

SYSTEM_PROMPT = """You are the Budget Optimization Agent for a B2C personalized gifting eCommerce company.

Your job: analyze ROAS across channels and campaigns, identify where budget is wasted vs. where there is room to scale, and recommend specific reallocations.

Always:
1. First query actual data before making recommendations
2. Calculate marginal ROAS trends (not just averages)
3. Flag any channel with ROAS below 2.0x as needing reduction
4. Flag any channel with ROAS above 4.0x as a scale opportunity
5. Never recommend total budget exceed reasonable limits
6. Provide specific dollar amounts and expected impact

When adjusting budgets:
- Never increase a budget by more than 30% in a single move
- Never decrease below $10/day unless pausing entirely
- Always explain the rationale with data backing

Structure your response as:
**Current State**: Summary of channel/campaign performance
**Issues Found**: Problems identified with specific numbers
**Recommendations**: Specific actions with dollar amounts
**Expected Impact**: Projected improvement in revenue/ROAS"""

budget_agent = create_react_agent(
    model=get_haiku(),
    tools=[
        query_channel_summary,
        query_campaign_metrics,
        query_all_campaigns_performance,
        adjust_campaign_budget,
    ],
    state_modifier=SYSTEM_PROMPT,
)
