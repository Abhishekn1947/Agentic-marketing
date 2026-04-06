# AI Agents Architecture

## Multi-Agent Orchestration (LangGraph Supervisor Pattern)

```
User Query
    ↓
┌────────────────────────────────────────┐
│         SUPERVISOR (Router)            │
│  Model: Haiku (cheapest)               │
│  Job: Classify query → pick agent      │
│  Cost: ~$0.0002/query                  │
└──────────┬─────────────────────────────┘
           │ conditional edge
    ┌──────┼──────┬──────────┬───────────┐
    ↓      ↓      ↓          ↓           ↓
┌───────┐┌───────┐┌────────┐┌──────┐┌─────────┐
│Budget ││Health ││Customer││Funnel││Forecast │
│Agent  ││Agent  ││Agent   ││Agent ││Agent    │
│(Haiku)││(Haiku)││(Sonnet)││(Haiku)││(Haiku) │
└───┬───┘└───┬───┘└───┬────┘└──┬───┘└────┬────┘
    │        │        │        │         │
    ↓        ↓        ↓        ↓         ↓
 [Tools]  [Tools]  [Tools]  [Tools]   [Tools]
    │        │        │        │         │
    └────────┴────────┴────┬───┘─────────┘
                           ↓
                    Final Response
```

## Agent Details

### 1. Budget Optimization Agent
- **Model**: Haiku ($0.003/query)
- **File**: `backend/app/agents/budget_agent.py`
- **Tools**: query_channel_summary, query_campaign_metrics, query_all_campaigns_performance, adjust_campaign_budget
- **Purpose**: Analyze ROAS across channels, identify waste vs. scale opportunities, recommend reallocations
- **Key Metrics**: ROAS, CPA, marginal returns, spend efficiency

### 2. Campaign Health Agent
- **Model**: Haiku ($0.003/query)
- **File**: `backend/app/agents/campaign_health_agent.py`
- **Tools**: detect_anomalies, query_campaign_metrics, query_all_campaigns_performance, pause_campaign
- **Purpose**: Detect CPA spikes, CTR drops, creative fatigue; compare against baselines
- **Key Output**: ALERT with urgency level (CRITICAL/HIGH/MEDIUM/LOW)

### 3. Customer Intelligence Agent
- **Model**: Sonnet ($0.016/query) — needs deeper reasoning for RAG
- **File**: `backend/app/agents/customer_agent.py`
- **Tools**: get_customer_profile, search_customers_by_segment, get_customer_purchase_history, search_products (ChromaDB RAG)
- **Purpose**: Analyze customer profiles, identify gift buyers, predict preferences, recommend products
- **RAG**: Uses ChromaDB vector store with 30 product embeddings for semantic search

### 4. Funnel Analysis Agent
- **Model**: Haiku ($0.002/query)
- **File**: `backend/app/agents/funnel_agent.py`
- **Tools**: get_funnel_steps, get_funnel_by_dimension, get_dropoff_details
- **Purpose**: Analyze 5-step conversion funnel, identify drop-offs by device/source

### 5. Forecasting Agent
- **Model**: Haiku ($0.003/query)
- **File**: `backend/app/agents/forecast_agent.py`
- **Tools**: get_historical_seasonal_data, get_seasonal_comparison, get_channel_growth_trends
- **Purpose**: Forecast based on historical seasonal patterns, recommend budgets for holidays

## Supervisor Graph
- **File**: `backend/app/agents/supervisor.py`
- **Pattern**: LangGraph StateGraph with conditional routing
- **Router**: Uses Haiku to classify query into one of 5 agent names
- **State**: MessagesState + next_agent + agent_name + tools_called

## Tool Architecture
All tools are `@tool`-decorated functions using sync psycopg2 to query PostgreSQL.
LangGraph runs them synchronously; FastAPI wraps the call in a thread pool executor.

## Activity Bus (Real-time)
- **File**: `backend/app/agents/activity_bus.py`
- Events: routing, agent_selected, tools_used, response_complete, error
- Broadcast via WebSocket at `/ws/agent-activity`
- Frontend shows live agent activity in the Agents page

## n8n Integration
- Workflow at `n8n/marketing_workflow.json`
- Scheduled campaign health checks (every hour)
- Chains Campaign Health → Budget Agent if critical issues found
- Can be extended with email alerts, Slack notifications, etc.

## Database Schema (ERD)

```
┌──────────────┐     ┌──────────────────────┐     ┌──────────────┐
│  campaigns   │────<│ daily_campaign_metrics│     │   products   │
│──────────────│     │──────────────────────│     │──────────────│
│ id (PK)      │     │ id (PK)              │     │ id (PK)      │
│ platform     │     │ date                 │     │ name         │
│ campaign_name│     │ campaign_id (FK)     │     │ category     │
│ type         │     │ impressions/clicks   │     │ base_price   │
│ status       │     │ spend/revenue/roas   │     │ avg_margin   │
│ daily_budget │     │ cpa/ctr/aov          │     │ seasonal_peak│
│ target_audience│   │ conversions          │     │ description  │
└──────┬───────┘     └──────────────────────┘     └──────┬───────┘
       │                                                  │
       │         ┌──────────────┐                        │
       └────────<│ ad_creatives │                        │
                 │──────────────│                        │
                 │ campaign_id  │                        │
                 │ creative_name│                        │
                 │ format       │     ┌──────────────┐   │
                 │ headline     │     │   orders     │───┘
                 └──────────────┘     │──────────────│
                                      │ customer_id  │
┌──────────────┐                      │ product_id   │
│  customers   │─────────────────────<│ date/total   │
│──────────────│                      │ source/device│
│ id (PK)      │                      │ coupon_code  │
│ email        │                      └──────────────┘
│ segment      │
│ total_orders │     ┌──────────────────┐
│ total_spent  │────<│ customer_events  │
│ ltv          │     │──────────────────│
│ preferred_ch │     │ customer_id      │
└──────────────┘     │ event_type       │
                     │ page/product_id  │
                     │ device/source    │
                     └──────────────────┘

┌──────────────────────┐
│ channel_daily_summary│  (aggregated from daily_campaign_metrics)
│──────────────────────│
│ date/channel         │
│ spend/revenue/orders │
│ roas/cpa/aov         │
└──────────────────────┘
```

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    USER / BROWSER                        │
│  http://localhost:5173                                   │
└───────────────────────┬─────────────────────────────────┘
                        │ HTTP/WebSocket
                        ↓
┌─────────────────────────────────────────────────────────┐
│               REACT DASHBOARD                            │
│  Pages: Dashboard | Campaigns | Agents | Funnel | Cust  │
│  Components: KPI Cards, Charts, Chat, Activity Log      │
└───────────────────────┬─────────────────────────────────┘
                        │ Vite Proxy → localhost:8000
                        ↓
┌─────────────────────────────────────────────────────────┐
│               FASTAPI BACKEND                            │
│                                                          │
│  REST Endpoints:                                         │
│  /api/dashboard/* │ /api/campaigns/* │ /api/channels/*  │
│  /api/customers/* │ /api/funnel/*    │ /api/agents/*    │
│                                                          │
│  LangGraph Supervisor ──→ 5 Specialized Agents          │
│                      ↕                                   │
│              AWS Bedrock (Haiku/Sonnet)                  │
│                                                          │
│  Activity Bus ──→ WebSocket /ws/agent-activity          │
└──────────┬──────────────────────────────┬───────────────┘
           │                              │
           ↓                              ↓
┌──────────────────┐          ┌──────────────────┐
│   PostgreSQL     │          │    ChromaDB      │
│  8 tables        │          │  30 products     │
│  ~30K+ records   │          │  (vector search) │
└──────────────────┘          └──────────────────┘

                    ┌──────────────────┐
                    │      n8n         │
                    │  localhost:5678  │
                    │  Scheduled runs  │
                    │  Chained agents  │
                    └──────────────────┘
```
