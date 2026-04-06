# n8n Integration

Documentation for the n8n workflow automation layer of the AI Marketing Intelligence Platform.

---

## Overview

n8n is an open-source workflow automation tool that connects to our FastAPI backend via HTTP requests. It enables:

- **Scheduled agent runs** -- Automatically check campaign health every hour
- **Multi-agent chaining** -- If the health check finds critical issues, automatically ask the budget agent for reallocation advice
- **Conditional logic** -- Branch workflows based on agent response content
- **Extensibility** -- Add Slack, email, or webhook notifications downstream

n8n runs on `http://localhost:5678` and communicates with the backend at `http://localhost:8000`.

---

## How n8n Connects to the Backend

n8n uses **HTTP Request nodes** to call our REST API. The primary integration point is the agent chat endpoint:

```
POST http://localhost:8000/api/agents/chat
Content-Type: application/json

{"message": "Check all campaigns for performance issues..."}
```

The backend processes the query through the LangGraph supervisor, routes to the appropriate agent, and returns a JSON response:

```json
{
  "response": "ALERT: Meta Prospecting CPA up 80%...",
  "agent_used": "campaign_health",
  "tools_called": ["detect_anomalies", "query_campaign_metrics"]
}
```

n8n can then parse this response, check for keywords like "CRITICAL", and branch to follow-up actions.

---

## Architecture Position

```
+-------------------+          +-------------------+          +-------------------+
|   n8n Workflow     |   HTTP   |   FastAPI Backend  |  Tools  |   PostgreSQL      |
|   (Scheduler)      |--------->|   /api/agents/chat |-------->|   + ChromaDB      |
|                    |<---------|                    |<--------|                   |
|   localhost:5678   |   JSON   |   localhost:8000   |         |   localhost:5432  |
+-------------------+          +-------------------+          +-------------------+
        |
        | (conditional)
        v
+-------------------+
|  Notifications     |
|  - Slack webhook   |
|  - Email (SMTP)    |
|  - Custom webhook  |
+-------------------+
```

---

## Marketing Agent Health Monitor Workflow

The included workflow (`n8n/marketing_workflow.json`) implements an automated campaign monitoring pipeline.

### Workflow Diagram

```
+----------------+     +---------------------+     +--------------+
|  Every Hour    |---->| Campaign Health      |---->| Is Critical? |
|  (Schedule     |     | Check                |     | (IF node)    |
|   Trigger)     |     | POST /agents/chat    |     |              |
+----------------+     +---------------------+     +------+-------+
                                                          |
                                              +-----------+-----------+
                                              |                       |
                                         YES (true)              NO (false)
                                              |                       |
                                              v                       v
                                   +------------------+    +------------------+
                                   | Get Budget Advice |    | Funnel Analysis  |
                                   | POST /agents/chat |    | POST /agents/chat|
                                   +--------+---------+    +--------+---------+
                                            |                       |
                                            v                       v
                                   +------------------------------------------+
                                   |              Log Results                  |
                                   |  (Code node: format + timestamp)          |
                                   +------------------------------------------+
```

### Node Details

#### 1. Schedule Trigger ("Every Hour")

| Property | Value |
|:---------|:------|
| Type | `n8n-nodes-base.scheduleTrigger` |
| Interval | Every 1 hour |
| Purpose | Kick off the monitoring pipeline on a recurring schedule |

#### 2. Campaign Health Check

| Property | Value |
|:---------|:------|
| Type | `n8n-nodes-base.httpRequest` |
| Method | POST |
| URL | `http://localhost:8000/api/agents/chat` |
| Body | `{"message": "Check all campaigns for performance issues, anomalies, and budget waste. Provide a summary."}` |

This sends a natural language query to our backend. The LangGraph supervisor routes it to the **Campaign Health Agent**, which calls `detect_anomalies` and `query_all_campaigns_performance` to scan for problems.

#### 3. Is Critical? (Conditional)

| Property | Value |
|:---------|:------|
| Type | `n8n-nodes-base.if` |
| Condition | `response` field contains the string `"CRITICAL"` |
| True branch | Get Budget Advice |
| False branch | Funnel Analysis |

The Campaign Health Agent tags urgent issues with "CRITICAL" in its response. This node branches the workflow based on severity.

#### 4. Get Budget Advice (Critical Path)

| Property | Value |
|:---------|:------|
| Type | `n8n-nodes-base.httpRequest` |
| Method | POST |
| URL | `http://localhost:8000/api/agents/chat` |
| Body | `{"message": "Based on current performance issues, how should we reallocate our budget to maximize ROAS?"}` |

If a critical issue is found, this node chains to the **Budget Agent** for reallocation recommendations.

#### 5. Funnel Analysis (Non-Critical Path)

| Property | Value |
|:---------|:------|
| Type | `n8n-nodes-base.httpRequest` |
| Method | POST |
| URL | `http://localhost:8000/api/agents/chat` |
| Body | `{"message": "What is the conversion funnel looking like? Any drop-off points we should address?"}` |

For non-critical situations, the workflow checks the funnel for optimization opportunities.

#### 6. Log Results

| Property | Value |
|:---------|:------|
| Type | `n8n-nodes-base.code` |
| Purpose | Format the health check response with timestamp and status |

Output:
```json
{
  "timestamp": "2026-03-15T14:00:00.000Z",
  "agent": "campaign_health",
  "tools_called": ["detect_anomalies", "query_campaign_metrics"],
  "summary": "ALERT: Meta Prospecting CPA up 80%...",
  "status": "critical"
}
```

---

## Importing the Workflow

1. Start n8n:
   ```bash
   n8n start
   ```
2. Open `http://localhost:5678` in your browser
3. Go to **Workflows** > **Import from File**
4. Select `n8n/marketing_workflow.json`
5. The workflow appears in the editor. Click **Activate** to enable the schedule.

Make sure the FastAPI backend is running on port 8000 before activating.

---

## Multi-Agent Chaining

The workflow demonstrates a key pattern: **chaining agents based on the output of a previous agent**. The flow is:

1. **Campaign Health Agent** scans for issues
2. If issues are critical, the **Budget Agent** provides reallocation advice
3. If issues are non-critical, the **Funnel Agent** looks for optimization opportunities

This pattern can be extended to any sequence of agents. For example:

```
Campaign Health -> Budget Agent -> Forecast Agent
     (find issue)   (reallocate)   (project impact)
```

Each agent call is a separate HTTP request to `POST /api/agents/chat`. The supervisor routes each message to the appropriate agent based on content.

---

## Extending with Notifications

### Slack Notification

Add a Slack node after the Log Results node:

```
Log Results --> Slack
                |
                v
          #marketing-alerts channel
          "CRITICAL: Meta Prospecting CPA up 80%.
           Budget Agent recommends shifting $200/day
           to Google Shopping."
```

n8n Configuration:
1. Add a **Slack** node
2. Configure with your Slack webhook URL or OAuth token
3. Set channel to `#marketing-alerts`
4. Set message to reference `{{$json.summary}}` from the previous node

### Email Notification

Add an Email (SMTP) node:

```
Log Results --> Send Email
                |
                v
          To: marketing-team@company.com
          Subject: "[CRITICAL] Campaign Alert"
          Body: Agent analysis + recommendations
```

### Custom Webhook

Send the results to any external system:

```
Log Results --> HTTP Request
                |
                v
          POST https://your-api.com/alerts
          Body: { status, summary, recommendations }
```

---

## Additional Workflow Ideas

### Daily Forecast Report

```
+----------------+     +------------------+     +-----------+
| Every Day 9am  |---->| Forecast Agent   |---->| Send Email|
|                |     | "What should we  |     | to CMO    |
|                |     |  expect this     |     |           |
|                |     |  week?"          |     |           |
+----------------+     +------------------+     +-----------+
```

### Weekly Customer Segment Analysis

```
+----------------+     +------------------+     +------------------+
| Every Monday   |---->| Customer Agent   |---->| Customer Agent   |
|                |     | "Who are my top  |     | "What should I   |
|                |     |  gift buyers?"   |     |  recommend to    |
|                |     |                  |     |  lapsed users?"  |
+----------------+     +------------------+     +------------------+
```

### Real-Time Anomaly Response

```
+----------------+     +------------------+     +--------------+     +----------+
| Every 15 min   |---->| Health Agent     |---->| Is ROAS < 1? |---->| Pause    |
|                |     | "Any campaigns   |     |              |     | Campaign |
|                |     |  losing money?"  |     |              |     | via API  |
+----------------+     +------------------+     +--------------+     +----------+
```

For the pause action, call:
```
PUT http://localhost:8000/api/campaigns/{id}/status
{"status": "paused"}
```

---

## How n8n Fits Into the Overall Architecture

```
+------------------------------------------------------------------+
|                    COMPLETE SYSTEM                                 |
|                                                                   |
|  USER (Browser)                                                   |
|    |                                                              |
|    v                                                              |
|  React Dashboard  <--REST/WS-->  FastAPI Backend                  |
|    - Manual chat                   - LangGraph Supervisor         |
|    - View recommendations          - 5 AI Agents                  |
|    - Approve/reject actions        - Activity Bus (WebSocket)     |
|                                    - REST API                     |
|                                         ^                         |
|                                         |                         |
|  n8n (Automation)  ------HTTP POST------+                         |
|    - Scheduled health checks                                      |
|    - Multi-agent chaining                                         |
|    - Conditional branching                                        |
|    - Notifications (Slack, email)                                 |
|                                                                   |
|  The user interacts manually via the dashboard.                   |
|  n8n runs automated workflows in the background.                  |
|  Both use the same API and the same agents.                       |
+------------------------------------------------------------------+
```

n8n does not replace the dashboard -- it complements it. The dashboard is for **interactive analysis** (ask questions, view data, approve recommendations). n8n is for **automated monitoring** (scheduled checks, alerting, chained agent workflows).

---

## Related Documentation

- [Architecture](./architecture.md) -- System architecture overview
- [API Reference](./api-reference.md) -- Endpoints that n8n calls
- [AI Agents](./agents.md) -- Agent specifications
- [Demo Guide](./demo-guide.md) -- How to demo n8n in an interview
