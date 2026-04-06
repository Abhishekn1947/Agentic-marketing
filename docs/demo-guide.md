# Demo Guide

A step-by-step walkthrough for demonstrating the AI Marketing Intelligence Platform in an interview or presentation setting.

---

## Pre-Demo Setup

Make sure all services are running before the demo:

```bash
# Terminal 1: Backend
source venv/bin/activate
python -m uvicorn backend.app.main:app --port 8000

# Terminal 2: Frontend
cd frontend && npm run dev

# Terminal 3 (optional): n8n
n8n start
```

Verify: Open `http://localhost:5173` -- the dashboard should load with charts and KPI cards.

---

## Demo Flow Overview

| # | Scenario | Agent | Duration | Key Talking Point |
|:--|:---------|:------|:---------|:------------------|
| 1 | Budget Optimization | Budget | 30s | ROAS-driven reallocation with real data |
| 2 | Anomaly Detection | Campaign Health | 30s | Proactive monitoring catches CPA spike |
| 3 | Customer Intelligence | Customer | 45s | RAG-powered personalization for gift buyers |
| 4 | Funnel Analysis | Funnel | 30s | Device-level conversion diagnostics |
| 5 | Seasonal Forecasting | Forecast | 30s | Data-driven holiday budget planning |

Total demo time: **3-5 minutes** for all 5 scenarios.

---

## Scenario 1: Budget Optimization

### Navigate To
Agents page (`http://localhost:5173` > click "Agents" in sidebar)

### Query to Type
```
How should I allocate my marketing budget across channels to maximize ROAS?
```

### What to Expect
The supervisor routes to the **Budget Agent**, which calls:
1. `query_channel_summary` -- pulls channel-level spend, revenue, ROAS
2. `query_all_campaigns_performance` -- compares all active campaigns

The agent responds with:
- **Current State**: Channel performance summary with ROAS per channel
- **Issues Found**: Meta Prospecting ROAS at ~1.75x (below breakeven threshold of 2.0x)
- **Recommendations**: Shift budget from underperforming Meta Prospecting to high-ROAS Google Shopping
- **Expected Impact**: Projected revenue improvement

### Activity Log
Watch the right panel -- you will see real-time events:
1. "Analyzing query..." (routing)
2. "Routed to budget agent" (agent_selected)
3. "budget called: query_channel_summary, query_all_campaigns_performance" (tools_used)
4. "budget agent completed analysis" (response_complete)

### Talking Points
- "The agent does not just report numbers -- it reasons about marginal returns and recommends specific dollar amounts."
- "It pulls live data from PostgreSQL, so every recommendation is grounded in actual campaign performance."
- "The ROAS threshold rules (below 2.0x = reduce, above 4.0x = scale) are built into the system prompt as guardrails."
- "Budget adjustments are capped at 30% per move to prevent over-correction."

---

## Scenario 2: Anomaly Detection

### Query to Type
```
Are there any campaign performance issues or anomalies I should know about?
```

### What to Expect
The supervisor routes to the **Campaign Health Agent**, which calls:
1. `detect_anomalies` -- compares last 7 days vs. 30-day baseline for every campaign
2. `query_campaign_metrics` -- drills into flagged campaigns

The agent responds with:
- **ALERT**: Meta Prospecting (US_Prospecting_Blankets) CPA spiked ~80% above baseline
- **Root Cause**: Likely creative fatigue or audience saturation
- **Recommendation**: Reduce budget, refresh creatives, or pause and investigate
- **Urgency**: HIGH or CRITICAL

The CPA spike is real -- it is built into the seeded data (campaign ID 6 has a 1.8x CPA multiplier in the last 7 days).

### Talking Points
- "This agent runs proactively, not reactively. In production, n8n schedules it every hour."
- "The anomaly detection compares recent 7-day averages against 30-day baselines -- statistically grounded."
- "It does not just say 'CPA went up' -- it diagnoses the likely cause and recommends a specific action."
- "The urgency system (CRITICAL/HIGH/MEDIUM/LOW) helps the team prioritize what to fix first."

---

## Scenario 3: Customer Intelligence

### Query to Type
```
Tell me about customer 4021 and what products I should recommend to them
```

(You can use any customer ID from 4001-4500. Try a few to show different segments.)

### What to Expect
The supervisor routes to the **Customer Agent** (Sonnet -- more capable model), which calls:
1. `get_customer_profile` -- pulls full profile with segment, channel, orders
2. `get_customer_purchase_history` -- shows every order with gift detection
3. `search_products` -- ChromaDB semantic search for relevant recommendations

The agent responds with:
- **Customer Profile**: Segment, preferred channel, geographic location, device
- **Purchase Patterns**: What they buy, whether they are a gift buyer (shipping_address_differs), seasonal patterns
- **Recommendations**: Specific products matched to their purchase history using RAG
- **Predicted Value**: When they are likely to buy next, LTV trajectory

### Talking Points
- "This agent uses Sonnet instead of Haiku because it needs deeper reasoning for cross-referencing purchase history with the product catalog."
- "The product recommendations come from ChromaDB semantic search -- not keyword matching, but actual understanding of product descriptions."
- "Notice the gift detection: when shipping address differs from billing, the system identifies this as a gift purchase. That is critical for a gifting eCommerce company."
- "The preferred_channel field tells us HOW to reach this customer -- email, not push notifications. Personalized outreach."

### Alternative Queries
```
Who are my top gift buyers?
```
```
What should I recommend to loyal repeaters for Father's Day?
```

---

## Scenario 4: Funnel Analysis

### Query to Type
```
Where are we losing customers in the conversion funnel, and why?
```

### What to Expect
The supervisor routes to the **Funnel Agent**, which calls:
1. `get_funnel_steps` -- overall funnel counts and drop-off rates
2. `get_funnel_by_dimension("device")` -- compares mobile vs. desktop
3. `get_dropoff_details("add_to_cart")` -- analyzes the worst drop-off step

The agent responds with:
- **Funnel Overview**: Conversion rates at each step vs. benchmarks
- **Problem Areas**: Steps with the highest drop-off (e.g., product_view to add_to_cart)
- **Root Cause**: Mobile conversion significantly lagging desktop; Meta traffic dropping off at checkout
- **Fix Recommendations**: Specific UX changes ranked by expected impact

### Talking Points
- "The agent knows gifting eCommerce benchmarks -- it compares our funnel against industry standards, not arbitrary numbers."
- "It automatically segments by device and source to find WHERE the problem is, not just THAT there is a problem."
- "The root cause analysis considers the gifting context: gift buyers browse more products before committing, so a lower product_view-to-cart rate is expected for this segment."
- "Recommendations are actionable: 'compress hero image on mobile' or 'add gift wrapping option at checkout' -- not vague suggestions."

---

## Scenario 5: Seasonal Forecasting

### Query to Type
```
What should our marketing budget be for Mother's Day?
```

### What to Expect
The supervisor routes to the **Forecast Agent**, which calls:
1. `get_historical_seasonal_data` -- pulls monthly revenue trends
2. `get_seasonal_comparison(5)` -- compares May performance across years
3. `get_channel_growth_trends` -- identifies which channels are accelerating

The agent responds with:
- **Historical Analysis**: Monthly revenue trends showing seasonal spikes
- **Seasonal Patterns**: May historically drives ~3.0x baseline revenue (Mother's Day effect)
- **Forecast**: Revenue projection with confidence range
- **Budget Recommendation**: Conservative, moderate, and aggressive budget options with per-channel allocation

### Talking Points
- "The agent shows its math: base revenue times growth rate times seasonal multiplier. Transparent forecasting."
- "It recommends when to START ramping budget -- not just how much, but when."
- "The channel-level breakdown means the team knows exactly where to put each dollar."
- "Three budget tiers (conservative/moderate/aggressive) let the business choose their risk appetite."

---

## How to Explain the Architecture

When asked "Walk me through the architecture," follow this flow:

### 30-Second Version
> "It is a three-layer system. React dashboard on the front, FastAPI backend in the middle, PostgreSQL and ChromaDB on the bottom. The key is the LangGraph supervisor pattern in the middle layer -- a lightweight Haiku model classifies each query and routes it to one of five specialist agents. Each agent has its own tools to query the database, reasons over the data, and returns actionable recommendations. Real-time updates flow through WebSocket. n8n handles scheduled automation."

### 60-Second Version (Add Details)
> "Each agent is built with LangGraph's create_react_agent, which implements the ReAct loop -- reason, act, observe, repeat. The Budget Agent queries channel summaries and compares ROAS. The Campaign Health Agent runs anomaly detection against 30-day baselines. The Customer Agent uses ChromaDB for RAG-based product recommendations. The Funnel Agent analyzes the 5-step conversion funnel by device and source. The Forecast Agent pulls historical seasonal data for YoY comparison."
>
> "Sonnet powers the Customer Agent because it needs deeper reasoning for RAG. Everything else runs on Haiku to keep costs at three cents per full demo session."

### What Makes It Production-Level
> "Guardrails are built into every agent's system prompt -- budget caps, approval gates, anomaly thresholds. The Activity Bus provides real-time observability through WebSocket. n8n enables automated monitoring without human intervention. And the tool architecture is extensible -- adding a new data source is just adding a new @tool function."

---

## Key Selling Points to Emphasize

| Point | What to Say |
|:------|:------------|
| **Not a chatbot** | "These agents take actions -- adjust budgets, pause campaigns, trigger recommendations. They reason, not just respond." |
| **Multi-agent orchestration** | "The supervisor pattern means each agent is a specialist. The system knows WHICH expert to consult for each question." |
| **Grounded in data** | "Every recommendation comes from querying live data. No hallucination -- the agent sees the actual ROAS numbers before making suggestions." |
| **Domain expertise** | "The agents speak marketing: ROAS, CPA, AOV, funnel, attribution. The system prompts encode real marketing best practices." |
| **Cost efficient** | "Full 5-agent demo costs three cents. Haiku handles most agents; Sonnet only where deeper reasoning is needed." |
| **Observable** | "Watch the Activity Log -- you can see which agent was selected, which tools it called, in real time." |
| **Extensible** | "Adding a new agent is three files: agent, tools, register in supervisor. Adding n8n automation is drag-and-drop." |

---

## Common Interview Questions and Answers

### Q: Why did you use LangGraph instead of just calling the LLM directly?

> "LangGraph gives us the supervisor pattern -- a state machine that routes queries to specialist agents. Without it, you would either need one massive prompt that handles everything (unreliable, expensive) or manual routing logic. LangGraph's StateGraph provides typed state, conditional edges, and automatic tool calling through the ReAct agent. It is the right abstraction for multi-agent systems."

### Q: Why use multiple agents instead of one?

> "Separation of concerns. Each agent has a focused system prompt, specific tools, and clear guardrails. A budget agent should never accidentally pause a campaign. A customer agent should not be reasoning about CPA trends. Multiple agents also let us use different models per task -- Sonnet for complex RAG reasoning, Haiku for everything else."

### Q: How do you handle errors or bad recommendations?

> "Three layers. First, system prompt guardrails -- the budget agent cannot increase spend by more than 30%. Second, the recommendations system has an approval gate -- humans approve or reject before actions execute. Third, all agent activity is logged through the Activity Bus, so every decision is auditable."

### Q: How would this work in production with real marketing data?

> "The tool layer is the integration point. Right now, tools query our seeded PostgreSQL database. In production, you would swap in tools that call the Google Ads API, Meta Ads API, Klaviyo API, and GA4 Data API. The agent logic stays the same -- it still reasons about ROAS, CPA, and conversion rates. Only the data source changes."

### Q: What about hallucination?

> "The agents are tool-grounded. They MUST call tools to get data before making recommendations -- that is enforced by the system prompts ('Always query actual data before making recommendations'). The ReAct loop means the LLM sees real numbers from PostgreSQL, not fabricated data. For product recommendations, ChromaDB provides actual catalog items, not invented products."

### Q: How would you scale this?

> "Three areas. Horizontal: run multiple FastAPI workers behind a load balancer. Vertical: the ThreadPoolExecutor can be tuned for concurrent agent requests. Cost: Haiku makes this cheap already; you could add caching for repeated tool queries. For high-volume automated monitoring, n8n can batch queries and the agents can process them in parallel."

### Q: Why AWS Bedrock instead of the Anthropic API directly?

> "Bedrock provides managed infrastructure with built-in security controls, IAM integration, and no need to manage API keys directly. For an enterprise marketing platform, Bedrock's compliance certifications and VPC endpoints are important. The langchain_aws library makes switching between Bedrock models trivial."

### Q: What would you add next?

> "Three things: (1) A/B test analysis agent -- automatically detect winning variants and scale them. (2) Cross-agent coordination -- let the supervisor chain multiple agents for complex queries like 'Why is ROAS dropping AND what should we do about it.' (3) Human-in-the-loop approval workflows with Slack integration through n8n, so the team can approve budget changes from their phones."

---

## Related Documentation

- [Architecture](./architecture.md) -- Technical architecture reference
- [AI Agents](./agents.md) -- Detailed agent specifications
- [API Reference](./api-reference.md) -- Endpoint documentation
- [n8n Integration](./n8n-integration.md) -- Workflow automation details
- [Data Model](./data-model.md) -- Database schema and sample data
