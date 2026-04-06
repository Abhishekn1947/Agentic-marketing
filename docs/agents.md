# AI Agents

Documentation for the multi-agent AI system powering the Marketing Intelligence Platform.

---

## Multi-Agent Orchestration Overview

The platform uses the **LangGraph Supervisor Pattern** to orchestrate 5 specialized AI agents. A lightweight router (Claude Haiku) classifies each user query and delegates to the appropriate specialist agent. Each agent is built using `create_react_agent` from LangGraph's prebuilt module, which implements the ReAct (Reason + Act) loop -- the agent reasons about the query, calls tools to fetch data, and synthesizes a response.

**Key design decisions:**

- **Haiku for routing**: The supervisor uses the cheapest model (~$0.0002/query) since routing is a simple classification task.
- **Haiku for most agents**: Budget, Campaign Health, Funnel, and Forecast agents use Haiku (~$0.003/query) because their reasoning is tool-driven -- the tools return structured data and the LLM interprets it.
- **Sonnet for Customer Intelligence**: This agent needs deeper reasoning for RAG-based product recommendations and cross-referencing purchase history with product catalogs (~$0.016/query).
- **Sync tool execution**: All tools use synchronous `psycopg2` to query PostgreSQL. FastAPI wraps agent execution in a `ThreadPoolExecutor` so the async event loop is not blocked.

---

## LangGraph State Graph Visualization

```
                        +-------+
                        | START |
                        +---+---+
                            |
                            v
                    +---------------+
                    |    router     |
                    | (route_query) |
                    |  Haiku LLM   |
                    +-------+-------+
                            |
                  select_agent (conditional)
                            |
         +------+------+----+----+------+------+
         |      |      |         |      |      |
         v      v      v         v      v      |
     +------+ +----+ +----+ +------+ +------+  |
     |budget| |camp| |cust| |funnel| | fore |  |
     |      | |_hlth| |omer| |      | | cast |  |
     +--+---+ +-+--+ +-+--+ +--+---+ +--+---+  |
        |       |       |       |       |       |
        v       v       v       v       v       |
     +-----+ +-----+ +-----+ +-----+ +-----+   |
     | END | | END | | END | | END | | END |   |
     +-----+ +-----+ +-----+ +-----+ +-----+   |
                                                |
                         (default fallback) -----+
                         if no match -> budget
```

**Source**: `backend/app/agents/supervisor.py`

---

## Supervisor Routing Logic

The router node (`route_query`) sends the user's message to Haiku with a system prompt that maps query intents to agent names:

```python
ROUTER_PROMPT = """You are a marketing AI supervisor. Route the user's query
to the right specialist agent.

Agents:
- budget: Budget allocation, ROAS optimization, spend efficiency, channel
  comparison, budget reallocation
- campaign_health: Anomaly detection, CPA spikes, CTR drops, creative
  fatigue, campaign performance issues, alerts
- customer: Customer profiles, segmentation, personalization, purchase
  patterns, product recommendations, gift buyer analysis
- funnel: Conversion funnel analysis, drop-off investigation,
  device/source breakdown, checkout abandonment
- forecast: Future planning, seasonal predictions, budget forecasting,
  trend analysis, holiday planning

Respond with ONLY the agent name (one word)."""
```

The response is cleaned (lowered, quotes stripped) and fuzzy-matched against the agent registry keys. If no match is found, it falls back to `budget`.

---

## Agent Detailed Specifications

### 1. Budget Optimization Agent

| Property | Value |
|:---------|:------|
| **File** | `backend/app/agents/budget_agent.py` |
| **Model** | Claude Haiku 4.5 (`us.anthropic.claude-haiku-4-5-20251001-v1:0`) |
| **Temperature** | 0.1 |
| **Max Tokens** | 1024 |
| **Cost** | ~$0.003/query |

**Tools:**

| Tool | Description |
|:-----|:------------|
| `query_channel_summary(days)` | Channel-level spend, revenue, ROAS, CPA, orders |
| `query_campaign_metrics(campaign_id, days)` | Daily metrics for a specific campaign |
| `query_all_campaigns_performance(days)` | Aggregated performance for all active campaigns |
| `adjust_campaign_budget(campaign_id, new_daily_budget)` | Update a campaign's daily budget |

**System Prompt Summary:**
- Analyze ROAS across channels, identify waste vs. scale opportunities
- Flag channels with ROAS below 2.0x for reduction
- Flag channels with ROAS above 4.0x for scaling
- Never increase budget by more than 30% in a single move
- Provide specific dollar amounts and expected impact

**Response Structure:** Current State -> Issues Found -> Recommendations -> Expected Impact

**Sample Queries:**
- "How should I allocate my $10K daily budget across channels?"
- "Which campaigns have the best ROAS?"
- "Where am I wasting money?"

---

### 2. Campaign Health Agent

| Property | Value |
|:---------|:------|
| **File** | `backend/app/agents/campaign_health_agent.py` |
| **Model** | Claude Haiku 4.5 |
| **Temperature** | 0.1 |
| **Max Tokens** | 1024 |
| **Cost** | ~$0.003/query |

**Tools:**

| Tool | Description |
|:-----|:------------|
| `detect_anomalies(days)` | Compare recent metrics vs. 30-day baseline; flag >20% deviations |
| `query_campaign_metrics(campaign_id, days)` | Drill into specific campaign daily data |
| `query_all_campaigns_performance(days)` | Overview of all active campaigns |
| `pause_campaign(campaign_id)` | Pause an active campaign |

**Detection Rules:**
- CPA spike: recent 7-day avg CPA >25% above 30-day baseline
- CTR drop: recent 7-day avg CTR >20% below 30-day baseline
- ROAS collapse: recent 7-day ROAS below 1.5x
- Creative fatigue: CTR declining 3+ consecutive days
- Spend anomaly: daily spend deviates >40% from budget

**Response Structure:** ALERT -> Root Cause -> Recommendation -> Urgency (CRITICAL/HIGH/MEDIUM/LOW)

**Sample Queries:**
- "Are there any campaign performance issues?"
- "Check for anomalies in the last 7 days"
- "Which campaigns should I pause?"

---

### 3. Customer Intelligence Agent

| Property | Value |
|:---------|:------|
| **File** | `backend/app/agents/customer_agent.py` |
| **Model** | Claude Sonnet 4.5 (`us.anthropic.claude-sonnet-4-5-20250929-v1:0`) |
| **Temperature** | 0.2 |
| **Max Tokens** | 2048 |
| **Cost** | ~$0.016/query |

**Tools:**

| Tool | Description |
|:-----|:------------|
| `get_customer_profile(customer_id)` | Full profile with demographics, segment, orders |
| `search_customers_by_segment(segment, limit)` | Find top customers in a segment by LTV |
| `get_customer_purchase_history(customer_id)` | All orders with product details and gift signals |
| `search_products(query, n_results)` | ChromaDB semantic search over product catalog (RAG) |

**Key Segments:** `new_single`, `gift_buyer`, `loyal_repeater`, `holiday_one_time`, `lapsed`

**Gifting-Specific Insights:**
- Shipping address differs from billing = gift purchase
- Orders clustered around holidays = seasonal gift buyer
- High AOV with low frequency = premium gift buyer
- Coupon usage patterns = price sensitivity

**Response Structure:** Customer Profile -> Purchase Patterns -> Recommendations -> Predicted Value

**Sample Queries:**
- "Tell me about customer 4521"
- "Who are my top gift buyers?"
- "What should I recommend to loyal repeaters?"

---

### 4. Funnel Analysis Agent

| Property | Value |
|:---------|:------|
| **File** | `backend/app/agents/funnel_agent.py` |
| **Model** | Claude Haiku 4.5 |
| **Temperature** | 0.1 |
| **Max Tokens** | 1024 |
| **Cost** | ~$0.002/query |

**Tools:**

| Tool | Description |
|:-----|:------------|
| `get_funnel_steps(days)` | Step counts and drop-off rates across the 5-step funnel |
| `get_funnel_by_dimension(dimension, days)` | Funnel breakdown by `device` or `source` |
| `get_dropoff_details(step, days)` | Analyze sessions that dropped off at a specific step |

**Funnel Steps:** `page_view` -> `product_view` -> `add_to_cart` -> `checkout_start` -> `purchase`

**Benchmarks (Gifting eCommerce):**

| Transition | Healthy | Concerning |
|:-----------|:--------|:-----------|
| page_view -> product_view | 40-55% | <30% |
| product_view -> add_to_cart | 15-25% | <10% |
| add_to_cart -> checkout_start | 50-65% | <40% |
| checkout_start -> purchase | 60-75% | <50% |
| Overall conversion | 2-4% | <1.5% |

**Response Structure:** Funnel Overview -> Problem Areas -> Root Cause -> Fix Recommendations

**Sample Queries:**
- "Why did conversion rate drop this week?"
- "Where are we losing customers in the funnel?"
- "How does mobile conversion compare to desktop?"

---

### 5. Forecasting Agent

| Property | Value |
|:---------|:------|
| **File** | `backend/app/agents/forecast_agent.py` |
| **Model** | Claude Haiku 4.5 |
| **Temperature** | 0.1 |
| **Max Tokens** | 1024 |
| **Cost** | ~$0.003/query |

**Tools:**

| Tool | Description |
|:-----|:------------|
| `get_historical_seasonal_data(months_back)` | Monthly revenue, spend, orders, ROAS, AOV with MoM change |
| `get_seasonal_comparison(month)` | Compare a month's performance across available years (YoY) |
| `get_channel_growth_trends(days)` | Weekly revenue trends by channel with WoW change |

**Seasonal Events (Gifting Company):**

| Event | Timing | Budget Ramp |
|:------|:-------|:------------|
| Valentine's Day | Feb 14 | 3 weeks before |
| Mother's Day | 2nd Sunday of May | 4 weeks before |
| Father's Day | 3rd Sunday of June | 3 weeks before |
| Christmas | December | From early November |

**Response Structure:** Historical Analysis -> Seasonal Patterns -> Forecast -> Budget Recommendation (conservative/moderate/aggressive)

**Sample Queries:**
- "What should our marketing budget be for Mother's Day?"
- "Show me seasonal revenue trends"
- "How is each channel trending week over week?"

---

## Cost Breakdown

| Component | Cost per Query | Notes |
|:----------|:---------------|:------|
| Supervisor Router | ~$0.0002 | Haiku, ~50 tokens in/out |
| Budget Agent | ~$0.003 | Haiku + 2-3 tool calls |
| Campaign Health Agent | ~$0.003 | Haiku + 2-3 tool calls |
| Customer Agent | ~$0.016 | Sonnet + 2-4 tool calls + RAG |
| Funnel Agent | ~$0.002 | Haiku + 2-3 tool calls |
| Forecast Agent | ~$0.003 | Haiku + 2-3 tool calls |
| **Full 5-agent demo** | **~$0.03** | All agents called once |

Tool calls are free (local PostgreSQL and ChromaDB queries). The cost is entirely from LLM inference via AWS Bedrock.

---

## Complete Tool Reference

### Analytics Tools (`backend/app/tools/analytics_tools.py`)

```python
@tool
def query_channel_summary(days: int = 7) -> str
```
Get channel-level performance summary (spend, revenue, ROAS, CPA, orders) for the last N days. Returns a formatted table string.

```python
@tool
def query_campaign_metrics(campaign_id: int, days: int = 7) -> str
```
Get daily performance metrics for a specific campaign over the last N days. Returns date, spend, revenue, ROAS, CPA, conversions, CTR, impressions, clicks.

```python
@tool
def query_all_campaigns_performance(days: int = 7) -> str
```
Get aggregated performance for all active campaigns over the last N days. Returns ID, name, platform, type, budget, spend, revenue, ROAS, CPA, conversions.

```python
@tool
def detect_anomalies(days: int = 7) -> str
```
Compare recent campaign metrics against 30-day averages. Flags campaigns where CPA or ROAS deviated more than 20% from baseline.

### Campaign Tools (`backend/app/tools/campaign_tools.py`)

```python
@tool
def adjust_campaign_budget(campaign_id: int, new_daily_budget: float) -> str
```
Adjust the daily budget for a campaign. Validates the campaign is active and budget is positive. Returns old/new budget with percent change.

```python
@tool
def pause_campaign(campaign_id: int) -> str
```
Pause an active campaign. Validates the campaign exists and is currently active.

```python
@tool
def resume_campaign(campaign_id: int) -> str
```
Resume a paused campaign. Validates the campaign exists and is currently paused.

### Customer Tools (`backend/app/tools/customer_tools.py`)

```python
@tool
def get_customer_profile(customer_id: int) -> str
```
Get detailed customer profile including segment, preferred channel, geo, device, order history, and value metrics (AOV, LTV).

```python
@tool
def search_customers_by_segment(segment: str, limit: int = 10) -> str
```
Search customers by segment name. Valid segments: `new_single`, `gift_buyer`, `loyal_repeater`, `holiday_one_time`, `lapsed`. Returns top customers by LTV.

```python
@tool
def get_customer_purchase_history(customer_id: int) -> str
```
Get all orders for a customer with product details, coupon codes, source attribution, and gift purchase indicator (`shipping_address_differs`).

### Product Tools (`backend/app/tools/product_tools.py`)

```python
@tool
def search_products(query: str, n_results: int = 5) -> str
```
Semantic search over the product catalog using ChromaDB vector store. Returns ranked products with relevance scores, prices, margins, and seasonal peaks.

```python
@tool
def get_product_performance(product_id: int, days: int = 30) -> str
```
Get sales performance data for a specific product: order count, units sold, revenue, unique customers, and breakdown by traffic source.

```python
@tool
def get_top_products(days: int = 30, limit: int = 10) -> str
```
Get top-selling products by revenue for the last N days.

### Funnel Tools (`backend/app/tools/funnel_tools.py`)

```python
@tool
def get_funnel_steps(days: int = 30) -> str
```
Get funnel step counts and drop-off rates. Returns sessions at each step (page_view -> product_view -> add_to_cart -> checkout_start -> purchase) with overall conversion rate.

```python
@tool
def get_funnel_by_dimension(dimension: str = "device", days: int = 30) -> str
```
Get funnel breakdown by `device` or `source`. Shows conversion rate from top of funnel for each segment.

```python
@tool
def get_dropoff_details(step: str = "add_to_cart", days: int = 30) -> str
```
Analyze sessions that reached a funnel step but did not continue. Shows breakdown by source and device.

### Forecast Tools (`backend/app/tools/forecast_tools.py`)

```python
@tool
def get_historical_seasonal_data(months_back: int = 12) -> str
```
Get monthly revenue, spend, orders, ROAS, AOV with month-over-month change percentages.

```python
@tool
def get_seasonal_comparison(month: int) -> str
```
Compare a specific month's performance across available years. Shows YoY growth rates for revenue, orders, and customer acquisition.

```python
@tool
def get_channel_growth_trends(days: int = 90) -> str
```
Get weekly revenue trends by channel with week-over-week change. Classifies each channel as Growing, Declining, or Stable.

---

## AWS Bedrock Connection

Agents connect to AWS Bedrock via the `langchain_aws.ChatBedrockConverse` class.

**Configuration** (`backend/app/config.py`):

| Setting | Value |
|:--------|:------|
| `AWS_REGION` | `us-east-1` |
| `BEDROCK_MODEL_HAIKU` | `us.anthropic.claude-haiku-4-5-20251001-v1:0` |
| `BEDROCK_MODEL_SONNET` | `us.anthropic.claude-sonnet-4-5-20250929-v1:0` |

Credentials (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`) are loaded from `.env` via `pydantic-settings`.

**LLM Factory** (`backend/app/agents/llm.py`):

```python
def get_haiku() -> ChatBedrockConverse:
    return ChatBedrockConverse(
        model=settings.BEDROCK_MODEL_HAIKU,
        region_name=settings.AWS_REGION,
        temperature=0.1,
        max_tokens=1024,
    )

def get_sonnet() -> ChatBedrockConverse:
    return ChatBedrockConverse(
        model=settings.BEDROCK_MODEL_SONNET,
        region_name=settings.AWS_REGION,
        temperature=0.2,
        max_tokens=2048,
    )
```

---

## Related Documentation

- [Architecture](./architecture.md) -- System-level architecture, data flow, ERD
- [Data Model](./data-model.md) -- Full database schema with sample data
- [API Reference](./api-reference.md) -- Endpoint documentation
- [Demo Guide](./demo-guide.md) -- Demo walkthrough with sample queries
