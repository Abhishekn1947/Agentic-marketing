"""Supervisor graph -- routes user queries to the appropriate specialist agent."""
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import SystemMessage

from backend.app.agents.llm import get_haiku
from backend.app.agents.state import SupervisorState
from backend.app.agents.budget_agent import budget_agent
from backend.app.agents.campaign_health_agent import campaign_health_agent
from backend.app.agents.customer_agent import customer_agent
from backend.app.agents.funnel_agent import funnel_agent
from backend.app.agents.forecast_agent import forecast_agent

# ---------------------------------------------------------------------------
# Agent registry
# ---------------------------------------------------------------------------
AGENTS = {
    "budget": budget_agent,
    "campaign_health": campaign_health_agent,
    "customer": customer_agent,
    "funnel": funnel_agent,
    "forecast": forecast_agent,
}

# ---------------------------------------------------------------------------
# Router prompt
# ---------------------------------------------------------------------------
ROUTER_PROMPT = """You are a marketing AI supervisor. Route the user's query to the right specialist agent.

Agents:
- budget: Budget allocation, ROAS optimization, spend efficiency, channel comparison, budget reallocation, which channel to invest in
- campaign_health: Anomaly detection, CPA spikes, CTR drops, creative fatigue, campaign performance issues, alerts, what is going wrong
- customer: Customer profiles, segmentation, personalization, purchase patterns, product recommendations, gift buyer analysis, customer lookup
- funnel: Conversion funnel analysis, drop-off investigation, device/source breakdown, checkout abandonment, cart abandonment
- forecast: Future planning, seasonal predictions, budget forecasting, trend analysis, Mother's Day/Valentine's/Christmas planning, next month projections

Respond with ONLY the agent name (one word, e.g. "budget"). Pick the single best agent for the query."""

# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------

def route_query(state: SupervisorState) -> dict:
    """Use the LLM to pick the best agent for the user's query."""
    llm = get_haiku()
    messages = [
        SystemMessage(content=ROUTER_PROMPT),
        state["messages"][-1],
    ]
    response = llm.invoke(messages)
    agent_name = response.content.strip().lower().replace("'", "").replace('"', "")

    # Fuzzy match: handle minor variations the LLM might produce
    if agent_name not in AGENTS:
        for key in AGENTS:
            if key in agent_name:
                agent_name = key
                break
        else:
            agent_name = "budget"  # safe default

    return {"next_agent": agent_name, "agent_name": agent_name}


def run_budget(state: SupervisorState) -> dict:
    result = budget_agent.invoke({"messages": state["messages"]})
    return {
        "messages": result["messages"][-1:],
        "tools_called": _extract_tool_calls(result),
    }


def run_campaign_health(state: SupervisorState) -> dict:
    result = campaign_health_agent.invoke({"messages": state["messages"]})
    return {
        "messages": result["messages"][-1:],
        "tools_called": _extract_tool_calls(result),
    }


def run_customer(state: SupervisorState) -> dict:
    result = customer_agent.invoke({"messages": state["messages"]})
    return {
        "messages": result["messages"][-1:],
        "tools_called": _extract_tool_calls(result),
    }


def run_funnel(state: SupervisorState) -> dict:
    result = funnel_agent.invoke({"messages": state["messages"]})
    return {
        "messages": result["messages"][-1:],
        "tools_called": _extract_tool_calls(result),
    }


def run_forecast(state: SupervisorState) -> dict:
    result = forecast_agent.invoke({"messages": state["messages"]})
    return {
        "messages": result["messages"][-1:],
        "tools_called": _extract_tool_calls(result),
    }


def _extract_tool_calls(result: dict) -> list[str]:
    """Pull tool names from the agent's message history."""
    tool_names = []
    for msg in result.get("messages", []):
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            for tc in msg.tool_calls:
                tool_names.append(tc.get("name", "unknown"))
    return tool_names


# ---------------------------------------------------------------------------
# Conditional edge: router -> agent
# ---------------------------------------------------------------------------

def select_agent(state: SupervisorState) -> str:
    return state["next_agent"]


# ---------------------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------------------

graph = StateGraph(SupervisorState)

# Nodes
graph.add_node("router", route_query)
graph.add_node("budget", run_budget)
graph.add_node("campaign_health", run_campaign_health)
graph.add_node("customer", run_customer)
graph.add_node("funnel", run_funnel)
graph.add_node("forecast", run_forecast)

# Edges
graph.add_edge(START, "router")
graph.add_conditional_edges(
    "router",
    select_agent,
    {
        "budget": "budget",
        "campaign_health": "campaign_health",
        "customer": "customer",
        "funnel": "funnel",
        "forecast": "forecast",
    },
)
graph.add_edge("budget", END)
graph.add_edge("campaign_health", END)
graph.add_edge("customer", END)
graph.add_edge("funnel", END)
graph.add_edge("forecast", END)

# Compile
supervisor = graph.compile()
