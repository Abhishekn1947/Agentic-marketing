# API Reference

Complete REST API and WebSocket documentation for the AI Marketing Intelligence Platform.

**Base URL:** `http://localhost:8000`

**Authentication:** None (demo application). In production, add JWT or API key middleware.

**Content Type:** All endpoints accept and return `application/json`.

---

## Health Check

### `GET /api/health`

Simple health check to verify the backend is running.

**Response:**
```json
{"status": "healthy"}
```

**curl:**
```bash
curl http://localhost:8000/api/health
```

---

## Dashboard Endpoints

### `GET /api/dashboard/kpis`

Get high-level KPI summary for the dashboard cards.

**Query Parameters:**

| Parameter | Type | Default | Description |
|:----------|:-----|:--------|:------------|
| `days` | integer | 30 | Number of days to aggregate |

**Response Example:**
```json
{
  "total_revenue": 285420.50,
  "total_spend": 72840.00,
  "roas": 3.92,
  "total_orders": 4821,
  "aov": 59.21,
  "total_customers": 3240
}
```

**curl:**
```bash
curl "http://localhost:8000/api/dashboard/kpis?days=30"
```

---

### `GET /api/dashboard/revenue-timeseries`

Get daily revenue data for timeseries charts.

**Query Parameters:**

| Parameter | Type | Default | Description |
|:----------|:-----|:--------|:------------|
| `days` | integer | 30 | Number of days of data |

**Response Example:**
```json
[
  {"date": "2026-03-01", "revenue": 9540.25, "spend": 2430.00},
  {"date": "2026-03-02", "revenue": 8920.50, "spend": 2280.00},
  {"date": "2026-03-03", "revenue": 10120.75, "spend": 2550.00}
]
```

**curl:**
```bash
curl "http://localhost:8000/api/dashboard/revenue-timeseries?days=7"
```

---

## Campaign Endpoints

### `GET /api/campaigns`

List all campaigns with their current status and configuration.

**Response Example:**
```json
[
  {
    "id": 1,
    "platform": "google",
    "campaign_name": "US_Search_PhotoBooks_Brand",
    "type": "search",
    "status": "active",
    "daily_budget": 500.00,
    "start_date": "2025-04-05",
    "end_date": null,
    "target_audience": "brand_searchers"
  },
  {
    "id": 6,
    "platform": "meta",
    "campaign_name": "US_Prospecting_Blankets",
    "type": "prospecting",
    "status": "active",
    "daily_budget": 800.00,
    "start_date": "2025-04-05",
    "end_date": null,
    "target_audience": "lookalike_purchasers_1pct"
  }
]
```

**curl:**
```bash
curl http://localhost:8000/api/campaigns
```

---

### `GET /api/campaigns/{campaign_id}`

Get detailed information for a specific campaign including recent metrics.

**Path Parameters:**

| Parameter | Type | Description |
|:----------|:-----|:------------|
| `campaign_id` | integer | Campaign ID |

**Response Example:**
```json
{
  "campaign": {
    "id": 1,
    "platform": "google",
    "campaign_name": "US_Search_PhotoBooks_Brand",
    "type": "search",
    "status": "active",
    "daily_budget": 500.00
  },
  "metrics": [
    {
      "date": "2026-03-15",
      "spend": 485.20,
      "revenue": 2240.50,
      "roas": 4.62,
      "cpa": 11.55,
      "conversions": 42,
      "impressions": 12500,
      "clicks": 375,
      "ctr": 3.0
    }
  ]
}
```

**Error Response (404):**
```json
{"detail": "Campaign not found"}
```

**curl:**
```bash
curl http://localhost:8000/api/campaigns/1
```

---

### `PUT /api/campaigns/{campaign_id}/status`

Update a campaign's status to active or paused.

**Path Parameters:**

| Parameter | Type | Description |
|:----------|:-----|:------------|
| `campaign_id` | integer | Campaign ID |

**Request Body:**
```json
{"status": "paused"}
```

| Field | Type | Required | Values |
|:------|:-----|:---------|:-------|
| `status` | string | Yes | `"active"` or `"paused"` |

**Response Example:**
```json
{"campaign_id": 6, "status": "paused"}
```

**Error Response (400):**
```json
{"detail": "Status must be 'active' or 'paused'"}
```

**Error Response (404):**
```json
{"detail": "Campaign not found"}
```

**curl:**
```bash
curl -X PUT http://localhost:8000/api/campaigns/6/status \
  -H "Content-Type: application/json" \
  -d '{"status": "paused"}'
```

---

## Channel Endpoints

### `GET /api/channels/summary`

Get channel-level performance summary.

**Query Parameters:**

| Parameter | Type | Default | Description |
|:----------|:-----|:--------|:------------|
| `days` | integer | 30 | Number of days to aggregate |

**Response Example:**
```json
[
  {
    "channel": "google",
    "total_spend": 51000.00,
    "total_revenue": 213180.00,
    "roas": 4.18,
    "blended_cpa": 12.32,
    "orders": 4140,
    "aov": 51.49
  },
  {
    "channel": "meta",
    "total_spend": 78000.00,
    "total_revenue": 244920.00,
    "roas": 3.14,
    "blended_cpa": 17.22,
    "orders": 4530,
    "aov": 54.07
  }
]
```

**curl:**
```bash
curl "http://localhost:8000/api/channels/summary?days=30"
```

---

### `GET /api/channels/timeseries`

Get daily channel performance for timeseries charts.

**Query Parameters:**

| Parameter | Type | Default | Description |
|:----------|:-----|:--------|:------------|
| `days` | integer | 30 | Number of days of data |

**Response Example:**
```json
[
  {
    "date": "2026-03-15",
    "channel": "google",
    "spend": 1700.00,
    "revenue": 7110.00,
    "orders": 138
  }
]
```

**curl:**
```bash
curl "http://localhost:8000/api/channels/timeseries?days=7"
```

---

## Customer Endpoints

### `GET /api/customers/segments`

Get customer segment breakdown with aggregate metrics.

**Response Example:**
```json
[
  {
    "segment": "gift_buyer",
    "count": 150,
    "avg_ltv": 214.50,
    "avg_aov": 55.00,
    "avg_orders": 3.2
  },
  {
    "segment": "loyal_repeater",
    "count": 100,
    "avg_ltv": 676.00,
    "avg_aov": 65.00,
    "avg_orders": 8.4
  },
  {
    "segment": "new_single",
    "count": 150,
    "avg_ltv": 38.99,
    "avg_aov": 29.99,
    "avg_orders": 1.0
  }
]
```

**curl:**
```bash
curl http://localhost:8000/api/customers/segments
```

---

### `GET /api/customers/{customer_id}`

Get detailed customer profile with purchase history.

**Path Parameters:**

| Parameter | Type | Description |
|:----------|:-----|:------------|
| `customer_id` | integer | Customer ID (starts at 4001) |

**Response Example:**
```json
{
  "id": 4001,
  "email": "emma.a4001@email.com",
  "segment": "gift_buyer",
  "preferred_channel": "email",
  "geo": "US",
  "device": "mobile",
  "total_orders": 3,
  "total_spent": 165.00,
  "aov": 55.00,
  "ltv": 214.50,
  "first_order": "2025-08-15",
  "last_order": "2026-02-10",
  "orders": [
    {
      "id": 10001,
      "date": "2026-02-10",
      "product_name": "Photo Blanket 50x60",
      "quantity": 1,
      "total": 47.99,
      "coupon_code": "VDAY20",
      "source": "email_campaign"
    }
  ]
}
```

**Error Response (404):**
```json
{"detail": "Customer not found"}
```

**curl:**
```bash
curl http://localhost:8000/api/customers/4001
```

---

## Funnel Endpoints

### `GET /api/funnel/overview`

Get conversion funnel overview with step counts and drop-off rates.

**Query Parameters:**

| Parameter | Type | Default | Description |
|:----------|:-----|:--------|:------------|
| `days` | integer | 30 | Number of days to aggregate |

**Response Example:**
```json
{
  "steps": [
    {"step": "page_view", "sessions": 8500, "dropoff_rate": null},
    {"step": "product_view", "sessions": 4250, "dropoff_rate": 50.0},
    {"step": "add_to_cart", "sessions": 1275, "dropoff_rate": 70.0},
    {"step": "checkout_start", "sessions": 765, "dropoff_rate": 40.0},
    {"step": "purchase", "sessions": 535, "dropoff_rate": 30.1}
  ],
  "overall_conversion_rate": 6.29
}
```

**curl:**
```bash
curl "http://localhost:8000/api/funnel/overview?days=30"
```

---

### `GET /api/funnel/breakdown`

Get funnel breakdown by device type or traffic source.

**Query Parameters:**

| Parameter | Type | Default | Description |
|:----------|:-----|:--------|:------------|
| `by` | string | `"device"` | Dimension to break down by: `"device"` or `"source"` |
| `days` | integer | 30 | Number of days to aggregate |

**Response Example (by device):**
```json
{
  "dimension": "device",
  "data": {
    "mobile": {
      "page_view": 5100,
      "product_view": 2295,
      "add_to_cart": 688,
      "checkout_start": 344,
      "purchase": 241
    },
    "desktop": {
      "page_view": 2550,
      "product_view": 1402,
      "add_to_cart": 491,
      "checkout_start": 319,
      "purchase": 239
    }
  }
}
```

**curl:**
```bash
curl "http://localhost:8000/api/funnel/breakdown?by=device&days=30"
curl "http://localhost:8000/api/funnel/breakdown?by=source&days=30"
```

---

## Agent Endpoints

### `POST /api/agents/chat`

Send a natural language message to the AI supervisor. The supervisor routes the query to the appropriate specialist agent, which calls tools, reasons over the data, and returns a response.

**Request Body:**
```json
{"message": "How should I allocate my budget across channels?"}
```

| Field | Type | Required | Description |
|:------|:-----|:---------|:------------|
| `message` | string | Yes | Natural language query |

**Response Example:**
```json
{
  "response": "**Current State**: Based on the last 7 days of data...\n\n**Issues Found**: Meta Prospecting (Campaign 6) has ROAS of 1.75x...\n\n**Recommendations**: Shift $200/day from Meta Prospecting to Google Shopping...\n\n**Expected Impact**: +$800/day in incremental revenue",
  "agent_used": "budget",
  "tools_called": ["query_channel_summary", "query_all_campaigns_performance"]
}
```

**Error Response (500):**
```json
{"detail": "Agent error: <error message>"}
```

**curl:**
```bash
curl -X POST http://localhost:8000/api/agents/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "How should I allocate my budget across channels?"}'
```

**Typical Response Times:**
- Haiku agents: 2-5 seconds
- Sonnet agent (Customer): 4-8 seconds

---

### `GET /api/agents/recommendations`

Get pending agent recommendations (pre-populated for demo).

**Response Example:**
```json
[
  {
    "id": 1,
    "agent": "budget",
    "title": "Shift $200/day from Meta Prospecting to Google Shopping",
    "description": "Meta Prospecting ROAS is 1.75x (below breakeven). Google Shopping ROAS is 4.0x with room to scale. Estimated impact: +$800/day revenue.",
    "impact": "+$800/day",
    "status": "pending"
  },
  {
    "id": 2,
    "agent": "campaign_health",
    "title": "Pause blanket_lifestyle_A creative",
    "description": "CTR dropped from 2.5% to 1.5% over 14 days. blanket_lifestyle_B has 2x conversions at lower CPA.",
    "impact": "Save $380/day waste",
    "status": "pending"
  },
  {
    "id": 3,
    "agent": "customer",
    "title": "Launch Father's Day email to gift_buyer segment",
    "description": "142 gift buyers identified. 80% prefer email. Father's Day is approaching.",
    "impact": "+$6,200 projected",
    "status": "pending"
  }
]
```

**curl:**
```bash
curl http://localhost:8000/api/agents/recommendations
```

---

### `PUT /api/agents/recommendations/{rec_id}`

Approve or reject an agent recommendation.

**Path Parameters:**

| Parameter | Type | Description |
|:----------|:-----|:------------|
| `rec_id` | integer | Recommendation ID |

**Request Body:**
```json
{"status": "approved"}
```

| Field | Type | Required | Values |
|:------|:-----|:---------|:-------|
| `status` | string | Yes | `"approved"` or `"rejected"` |

**Response Example:**
```json
{"id": 1, "status": "approved"}
```

**Error Responses:**

| Code | Body | Condition |
|:-----|:-----|:----------|
| 400 | `{"detail": "Status must be 'approved' or 'rejected'"}` | Invalid status value |
| 404 | `{"detail": "Recommendation not found"}` | ID does not exist |

**curl:**
```bash
curl -X PUT http://localhost:8000/api/agents/recommendations/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "approved"}'
```

---

## WebSocket

### `WS /ws/agent-activity`

Real-time stream of agent activity events. Connect to receive live updates as agents process queries.

**Connection:**
```javascript
const ws = new WebSocket("ws://localhost:8000/ws/agent-activity");
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(data.type, data.detail);
};
```

**Event Types:**

| Type | Fields | Trigger |
|:-----|:-------|:--------|
| `routing` | `type`, `detail`, `timestamp` | Query received |
| `agent_selected` | `type`, `agent`, `detail`, `timestamp` | Supervisor picked an agent |
| `tools_used` | `type`, `agent`, `tools[]`, `detail`, `timestamp` | Agent called tools |
| `response_complete` | `type`, `agent`, `detail`, `timestamp` | Agent finished |
| `error` | `type`, `detail`, `timestamp` | Processing error |
| `heartbeat` | `type` | Keep-alive (every 30s of inactivity) |

**Sample Events (in order):**
```json
{"type": "routing", "detail": "Analyzing query: How should I allocate...", "timestamp": "2026-03-15T14:22:01.000Z"}
{"type": "agent_selected", "agent": "budget", "detail": "Routed to budget agent", "timestamp": "2026-03-15T14:22:01.200Z"}
{"type": "tools_used", "agent": "budget", "tools": ["query_channel_summary", "query_all_campaigns_performance"], "detail": "budget called: query_channel_summary, query_all_campaigns_performance", "timestamp": "2026-03-15T14:22:03.500Z"}
{"type": "response_complete", "agent": "budget", "detail": "budget agent completed analysis", "timestamp": "2026-03-15T14:22:05.100Z"}
```

**curl (WebSocket test with websocat):**
```bash
websocat ws://localhost:8000/ws/agent-activity
```

---

## Error Handling

All endpoints return standard HTTP error codes:

| Code | Description | Example |
|:-----|:------------|:--------|
| 200 | Success | Normal response |
| 400 | Bad Request | Invalid status value, missing required field |
| 404 | Not Found | Campaign/customer/recommendation ID does not exist |
| 500 | Internal Server Error | Agent execution failure, database error |

Error responses always include a `detail` field:
```json
{"detail": "Human-readable error message"}
```

---

## Endpoint Summary Table

| # | Method | Path | Description |
|:--|:-------|:-----|:------------|
| 1 | `GET` | `/api/health` | Health check |
| 2 | `GET` | `/api/dashboard/kpis` | Dashboard KPI summary |
| 3 | `GET` | `/api/dashboard/revenue-timeseries` | Revenue timeseries |
| 4 | `GET` | `/api/campaigns` | List all campaigns |
| 5 | `GET` | `/api/campaigns/{id}` | Campaign detail |
| 6 | `PUT` | `/api/campaigns/{id}/status` | Update campaign status |
| 7 | `GET` | `/api/channels/summary` | Channel performance summary |
| 8 | `GET` | `/api/channels/timeseries` | Channel timeseries |
| 9 | `GET` | `/api/customers/segments` | Customer segment breakdown |
| 10 | `GET` | `/api/customers/{id}` | Customer detail |
| 11 | `GET` | `/api/funnel/overview` | Funnel step counts |
| 12 | `GET` | `/api/funnel/breakdown` | Funnel by device/source |
| 13 | `POST` | `/api/agents/chat` | Chat with AI agents |
| 14 | `GET` | `/api/agents/recommendations` | Get recommendations |
| 15 | `PUT` | `/api/agents/recommendations/{id}` | Approve/reject recommendation |
| 16 | `WS` | `/ws/agent-activity` | Real-time agent activity |

---

## Related Documentation

- [Architecture](./architecture.md) -- System architecture and data flow
- [AI Agents](./agents.md) -- Agent specifications and tool reference
- [Data Model](./data-model.md) -- Database schema documentation
- [Demo Guide](./demo-guide.md) -- Walkthrough with sample queries
