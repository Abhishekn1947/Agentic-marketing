# Architecture

Detailed architecture documentation for the AI Marketing Intelligence Platform.

---

## System Architecture (3 Layers)

```
+===================================================================+
|                        PRESENTATION LAYER                         |
|                                                                   |
|  React 19 + TypeScript + Vite 8 + Tailwind v4 + Recharts         |
|                                                                   |
|  Pages:                                                           |
|    DashboardPage  - KPI cards, revenue timeseries, channel mix    |
|    CampaignsPage  - Campaign list, status toggle, detail view     |
|    AgentsPage     - Chat interface, activity log, recommendations |
|    FunnelPage     - Funnel visualization, device/source breakdown |
|    CustomersPage  - Segment overview, customer detail             |
|                                                                   |
|  API Client: Axios -> http://localhost:8000/api/*                 |
|  WebSocket:  ws://localhost:8000/ws/agent-activity                |
+==============================+====================================+
                               |
                    REST (JSON) + WebSocket
                               |
+==============================v====================================+
|                       ORCHESTRATION LAYER                         |
|                                                                   |
|  FastAPI Application (backend/app/main.py)                        |
|                                                                   |
|  Routers:                          LangGraph Supervisor:          |
|    /api/dashboard/*                  route_query (Haiku LLM)      |
|    /api/campaigns/*                       |                       |
|    /api/channels/*             +-----------+-----------+           |
|    /api/customers/*            |     |     |     |     |          |
|    /api/funnel/*               v     v     v     v     v          |
|    /api/agents/*            Budget Health Cust. Funnel Forecast   |
|    /ws/agent-activity       Agent  Agent  Agent Agent  Agent      |
|                                                                   |
|  Each agent: create_react_agent(model, tools, system_prompt)      |
|  Models: AWS Bedrock (ChatBedrockConverse)                        |
|    - Haiku 4.5 (budget, health, funnel, forecast, router)         |
|    - Sonnet 4.5 (customer intelligence -- deeper reasoning)       |
|                                                                   |
|  Activity Bus: async pub/sub for real-time agent events           |
|  Thread Pool: LangGraph runs sync; FastAPI wraps in executor      |
+==============+============================+=======================+
               |                            |
+==============v============+  +============v==============+
|       DATA LAYER          |  |        VECTOR STORE       |
|                           |  |                           |
|  PostgreSQL 16            |  |  ChromaDB                 |
|  DB: marketing_intelli-   |  |  Collection: products     |
|      gence                |  |  30 product embeddings    |
|  8 tables, ~30K+ rows     |  |  Semantic search for RAG  |
|                           |  |                           |
|  Async: asyncpg           |  |  Used by: Customer Agent  |
|  Sync:  psycopg2 (tools)  |  |  (product recommendations)|
+===========================+  +===========================+
```

---

## Data Flow Diagram

```
                          User types query in chat
                                    |
                                    v
                          +------------------+
                          |  React Frontend  |
                          |  POST /api/      |
                          |    agents/chat   |
                          +--------+---------+
                                   |
                    +--------------v--------------+
                    |  FastAPI agents router       |
                    |  1. Publish "routing" event  |
                    |  2. Run in thread pool       |
                    +-------------+----------------+
                                  |
                    +-------------v----------------+
                    |  LangGraph Supervisor         |
                    |  route_query() node           |
                    |  Haiku classifies query       |
                    |  -> returns agent name        |
                    +-------------+----------------+
                                  |
                     conditional_edges (select_agent)
                                  |
              +--------+----------+----------+---------+
              v        v          v          v         v
          +------+ +-------+ +--------+ +------+ +--------+
          |Budget| |Health | |Customer| |Funnel| |Forecast|
          |Agent | |Agent  | |Agent   | |Agent | |Agent   |
          +--+---+ +---+---+ +---+----+ +--+---+ +---+----+
             |         |         |          |         |
             v         v         v          v         v
          [Tools]   [Tools]   [Tools]    [Tools]   [Tools]
             |         |         |          |         |
             v         v         v          v         v
         PostgreSQL PostgreSQL ChromaDB PostgreSQL PostgreSQL
                               + PG
                                  |
                    +-------------v----------------+
                    |  Agent returns response       |
                    |  Extract: response text,      |
                    |    agent_used, tools_called    |
                    +-------------+----------------+
                                  |
                    +-------------v----------------+
                    |  Activity Bus publishes:      |
                    |    agent_selected             |
                    |    tools_used                 |
                    |    response_complete          |
                    +-------------+----------------+
                                  |
                         +--------v--------+
                         |  WebSocket push |-------> Agent Activity Log
                         |  to all clients |         (real-time UI)
                         +-----------------+
                                  |
                    +-------------v----------------+
                    |  HTTP Response (JSON)         |
                    |  { response, agent_used,      |
                    |    tools_called }             |
                    +------------------------------+
```

---

## Agent Orchestration Flow (LangGraph)

The supervisor uses the LangGraph `StateGraph` with a conditional routing pattern:

```
             START
               |
               v
         +----------+
         |  router  |   <- route_query(): Haiku classifies the query
         +----+-----+      into one of 5 agent names
              |
        conditional_edges (select_agent)
              |
     +--------+--------+--------+--------+
     v        v        v        v        v
 +------+ +-------+ +------+ +------+ +--------+
 |budget| |campaign| |custo-| |funnel| |forecast|
 |      | |_health | |mer   | |      | |        |
 +--+---+ +---+---+ +--+---+ +--+---+ +---+----+
    |          |        |        |         |
    v          v        v        v         v
   END        END      END      END       END
```

**State Schema** (`SupervisorState`):

| Field | Type | Description |
|:------|:-----|:------------|
| `messages` | `list[BaseMessage]` | LangChain message history (inherited from `MessagesState`) |
| `next_agent` | `str` | Agent name selected by the router |
| `agent_name` | `str` | Same as above (used in response) |
| `tools_called` | `list[str]` | Names of tools invoked by the agent |

**Router Prompt** (summarized): The supervisor classifies queries by keyword matching against agent descriptions:

| Agent Key | Handles |
|:----------|:--------|
| `budget` | ROAS optimization, spend efficiency, channel comparison, budget reallocation |
| `campaign_health` | Anomaly detection, CPA spikes, CTR drops, creative fatigue, alerts |
| `customer` | Customer profiles, segmentation, purchase patterns, product recommendations |
| `funnel` | Conversion funnel, drop-off investigation, device/source breakdown |
| `forecast` | Seasonal predictions, budget forecasting, trend analysis, holiday planning |

If the router cannot match, it defaults to `budget`.

---

## Database ERD

```
+---------------------------+          +----------------------------------+
|        campaigns          |          |     daily_campaign_metrics       |
+---------------------------+          +----------------------------------+
| id          INTEGER   PK  |----+     | id           INTEGER   PK (auto)|
| platform    VARCHAR(50)   |    |     | date         DATE               |
| campaign_name VARCHAR(255)|    +----<| campaign_id  INTEGER   FK       |
| type        VARCHAR(50)   |          | impressions  INTEGER            |
| status      VARCHAR(20)   |          | clicks       INTEGER            |
| daily_budget NUMERIC(10,2)|          | ctr          FLOAT              |
| start_date  DATE          |          | cpc          NUMERIC(10,2)      |
| end_date    DATE (null)   |          | spend        NUMERIC(10,2)      |
| target_audience VARCHAR   |          | conversions  INTEGER            |
+---------------------------+          | revenue      NUMERIC(10,2)      |
             |                         | roas         FLOAT              |
             |                         | cpa          NUMERIC(10,2)      |
             +----+                    | aov          NUMERIC(10,2)      |
                  |                    | cart_adds    INTEGER            |
                  v                    | checkout_starts INTEGER         |
+---------------------------+          +----------------------------------+
|       ad_creatives        |
+---------------------------+
| id           INTEGER  PK  |
| campaign_id  INTEGER  FK  |          +----------------------------------+
| creative_name VARCHAR(255)|          |          products                |
| format       VARCHAR(50)  |          +----------------------------------+
| headline     VARCHAR(500) |          | id           INTEGER   PK       |
| image_url    VARCHAR(500) |          | name         VARCHAR(255)       |
| status       VARCHAR(20)  |          | category     VARCHAR(100)       |
| created_date DATE         |          | base_price   NUMERIC(10,2)      |
+---------------------------+          | avg_margin   FLOAT              |
                                       | bestseller_rank INTEGER         |
+---------------------------+          | seasonal_peak VARCHAR(100)      |
|        customers          |          | description  TEXT               |
+---------------------------+          +----------------------------------+
| id          INTEGER   PK  |                     |
| email       VARCHAR(255)  |                     |  (product_id in orders)
| first_order DATE          |                     |
| last_order  DATE          |          +----------v-----------------------+
| total_orders INTEGER      |          |           orders                 |
| total_spent NUMERIC(10,2) |          +----------------------------------+
| aov         NUMERIC(10,2) |          | id             INTEGER   PK     |
| ltv         NUMERIC(10,2) |-----+---<| customer_id    INTEGER          |
| segment     VARCHAR(50)   |     |    | date           DATE             |
| preferred_channel VARCHAR |     |    | product_id     INTEGER          |
| geo         VARCHAR(10)   |     |    | product_name   VARCHAR(255)     |
| device      VARCHAR(20)   |     |    | quantity       INTEGER          |
+---------------------------+     |    | unit_price     NUMERIC(10,2)    |
             |                    |    | total          NUMERIC(10,2)    |
             |                    |    | coupon_code    VARCHAR(50)      |
             v                    |    | source         VARCHAR(50)      |
+---------------------------+     |    | device         VARCHAR(20)      |
|     customer_events       |     |    | shipping_address_differs BOOL   |
+---------------------------+     |    +----------------------------------+
| id          INTEGER PK(auto)|   |
| customer_id INTEGER         |---+
| session_id  VARCHAR(50)     |
| timestamp   DATETIME        |    +----------------------------------+
| event_type  VARCHAR(50)     |    |   channel_daily_summary          |
| page        VARCHAR(255)    |    +----------------------------------+
| product_id  INTEGER         |    | id              INTEGER PK(auto) |
| device      VARCHAR(20)     |    | date            DATE             |
| source      VARCHAR(50)     |    | channel         VARCHAR(50)      |
+-----------------------------+    | total_spend     NUMERIC(10,2)    |
                                   | total_revenue   NUMERIC(10,2)    |
                                   | orders          INTEGER          |
                                   | new_customers   INTEGER          |
                                   | returning_customers INTEGER      |
                                   | roas            FLOAT            |
                                   | blended_cpa     NUMERIC(10,2)    |
                                   | aov             NUMERIC(10,2)    |
                                   +----------------------------------+
```

**Relationships:**

- `daily_campaign_metrics.campaign_id` -> `campaigns.id` (FK)
- `ad_creatives.campaign_id` -> `campaigns.id` (FK)
- `orders.customer_id` -> `customers.id` (logical, not enforced FK)
- `orders.product_id` -> `products.id` (logical, not enforced FK)
- `customer_events.customer_id` -> `customers.id` (logical)
- `channel_daily_summary` is an aggregate of `daily_campaign_metrics` grouped by channel

---

## API Endpoint Reference

All endpoints are prefixed with `/api/` and return JSON.

### Dashboard

| Method | Path | Description |
|:-------|:-----|:------------|
| `GET` | `/api/dashboard/kpis?days=30` | KPI summary (total revenue, spend, ROAS, orders, AOV) |
| `GET` | `/api/dashboard/revenue-timeseries?days=30` | Daily revenue timeseries for charts |

### Campaigns

| Method | Path | Description |
|:-------|:-----|:------------|
| `GET` | `/api/campaigns` | List all campaigns with latest metrics |
| `GET` | `/api/campaigns/{campaign_id}` | Campaign detail with daily metrics history |
| `PUT` | `/api/campaigns/{campaign_id}/status` | Update campaign status (active/paused) |

### Channels

| Method | Path | Description |
|:-------|:-----|:------------|
| `GET` | `/api/channels/summary?days=30` | Channel-level performance summary |
| `GET` | `/api/channels/timeseries?days=30` | Daily channel timeseries for charts |

### Customers

| Method | Path | Description |
|:-------|:-----|:------------|
| `GET` | `/api/customers/segments` | Segment breakdown (count, avg LTV, avg AOV per segment) |
| `GET` | `/api/customers/{customer_id}` | Customer detail with purchase history |

### Funnel

| Method | Path | Description |
|:-------|:-----|:------------|
| `GET` | `/api/funnel/overview?days=30` | Funnel step counts and drop-off rates |
| `GET` | `/api/funnel/breakdown?by=device&days=30` | Funnel breakdown by device or source |

### Agents

| Method | Path | Description |
|:-------|:-----|:------------|
| `POST` | `/api/agents/chat` | Send a message to the AI supervisor; returns agent response |
| `GET` | `/api/agents/recommendations` | Get pending agent recommendations |
| `PUT` | `/api/agents/recommendations/{rec_id}` | Approve or reject a recommendation |

### System

| Method | Path | Description |
|:-------|:-----|:------------|
| `GET` | `/api/health` | Health check endpoint |

### WebSocket

| Protocol | Path | Description |
|:---------|:-----|:------------|
| `WS` | `/ws/agent-activity` | Real-time agent activity stream |

**Total: 14 REST endpoints + 1 WebSocket endpoint.**

---

## WebSocket Protocol

### Connection

```
ws://localhost:8000/ws/agent-activity
```

The server accepts the connection and subscribes the client to the `AgentActivityBus`. Events are pushed as JSON text frames.

### Event Types

| Event Type | Fields | Description |
|:-----------|:-------|:------------|
| `routing` | `type`, `detail`, `timestamp` | Query received, analysis starting |
| `agent_selected` | `type`, `agent`, `detail`, `timestamp` | Supervisor routed to a specific agent |
| `tools_used` | `type`, `agent`, `tools[]`, `detail`, `timestamp` | Agent called tools (list of tool names) |
| `response_complete` | `type`, `agent`, `detail`, `timestamp` | Agent finished processing |
| `error` | `type`, `detail`, `timestamp` | An error occurred during processing |
| `heartbeat` | `type` | Keep-alive sent after 30s of inactivity |

### Sample Event Sequence

```json
{"type": "routing", "detail": "Analyzing query: How should I allocate my budget...", "timestamp": "2026-03-15T14:22:01Z"}
{"type": "agent_selected", "agent": "budget", "detail": "Routed to budget agent", "timestamp": "2026-03-15T14:22:01Z"}
{"type": "tools_used", "agent": "budget", "tools": ["query_channel_summary", "query_all_campaigns_performance"], "detail": "budget called: query_channel_summary, query_all_campaigns_performance", "timestamp": "2026-03-15T14:22:03Z"}
{"type": "response_complete", "agent": "budget", "detail": "budget agent completed analysis", "timestamp": "2026-03-15T14:22:05Z"}
```

---

## Related Documentation

- [AI Agents](./agents.md) -- Agent specs, orchestration, tool reference
- [Data Model](./data-model.md) -- Full ERD with column types and sample data
- [API Reference](./api-reference.md) -- Detailed endpoint documentation with curl examples
- [n8n Integration](./n8n-integration.md) -- Workflow automation
- [Demo Guide](./demo-guide.md) -- Interview demo walkthrough
