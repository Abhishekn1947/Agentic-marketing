# AI Marketing Intelligence Platform

A production-grade, LangGraph-based multi-agent system that connects to eCommerce analytics and autonomously optimizes marketing performance for a B2C personalized gifting platform (Printerpix).

Five specialized AI agents -- powered by AWS Bedrock (Claude Haiku and Sonnet) -- analyze campaign performance, detect anomalies, profile customers, diagnose funnel drop-offs, and forecast seasonal demand. A LangGraph supervisor routes natural language queries to the right agent, which reasons over live PostgreSQL data and returns actionable recommendations.

---

## Architecture Overview

```
+-------------------------------------------------------------+
|                     REACT DASHBOARD                          |
|   Dashboard | Campaigns | Agents Chat | Funnel | Customers  |
|   KPI Cards   Recharts Graphs   Agent Activity Log           |
+-----------------------------+-------------------------------+
                              | REST API + WebSocket
+-----------------------------v-------------------------------+
|                  FASTAPI ORCHESTRATION LAYER                 |
|                                                              |
|  REST Endpoints:            LangGraph Supervisor (Haiku)     |
|  /api/dashboard/*           routes to 5 specialist agents    |
|  /api/campaigns/*                                            |
|  /api/channels/*     +--------+ +--------+ +-----------+     |
|  /api/customers/*    | Budget | | Health | | Customer  |     |
|  /api/funnel/*       | Agent  | | Agent  | | Agent     |     |
|  /api/agents/*       |(Haiku) | |(Haiku) | | (Sonnet)  |     |
|                      +---+----+ +---+----+ +-----+-----+     |
|                          |          |            |            |
|  Activity Bus -----> WebSocket /ws/agent-activity            |
+-------------+-----------------------------------+------------+
              |                                   |
+-------------v-----------+     +-----------------v-----------+
|      PostgreSQL 16      |     |         ChromaDB            |
|  marketing_intelligence |     |   30 product embeddings     |
|  8 tables, ~30K+ rows   |     |   (semantic search / RAG)   |
+-------------------------+     +-----------------------------+

         +---------------------------+
         |          n8n              |
         |   Scheduled agent runs   |
         |   Multi-agent chaining   |
         |   localhost:5678         |
         +---------------------------+
```

---

## Quick Start

```bash
# 1. Seed the database (run once -- creates tables and loads ~30K rows)
source venv/bin/activate
python -m backend.app.seed.seed_all

# 2. Start the backend (port 8000)
python -m uvicorn backend.app.main:app --port 8000

# 3. Start the frontend (port 5173, separate terminal)
cd frontend && npm run dev

# 4. (Optional) Start n8n for workflow automation (port 5678)
n8n start
```

Open **http://localhost:5173** for the dashboard. Navigate to the **Agents** page to chat with the AI.

---

## Tech Stack

| Layer | Technology | Purpose |
|:------|:-----------|:--------|
| **Frontend** | React 19, TypeScript, Vite 8, Tailwind CSS v4, Recharts | Dashboard, charts, agent chat UI |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy (async) | REST API, WebSocket, business logic |
| **Agent Orchestration** | LangGraph (StateGraph, supervisor pattern) | Multi-agent routing and execution |
| **LLM** | AWS Bedrock -- Claude Haiku 4.5, Claude Sonnet 4.5 | Agent reasoning and tool calling |
| **Database** | PostgreSQL 16 | Marketing analytics data (8 tables) |
| **Vector Store** | ChromaDB | Product catalog embeddings for RAG |
| **Workflow Automation** | n8n | Scheduled agent runs, chained workflows |
| **HTTP Client** | Axios | Frontend-to-backend communication |

---

## The 5 AI Agents

| Agent | Model | Cost/Query | Purpose |
|:------|:------|:-----------|:--------|
| **Budget Optimization** | Haiku | ~$0.003 | ROAS analysis, channel budget reallocation |
| **Campaign Health** | Haiku | ~$0.003 | Anomaly detection, CPA spikes, creative fatigue |
| **Customer Intelligence** | Sonnet | ~$0.016 | Customer profiles, segmentation, product recommendations (RAG) |
| **Funnel Analysis** | Haiku | ~$0.002 | Conversion funnel drop-off analysis by device/source |
| **Forecasting** | Haiku | ~$0.003 | Seasonal trends, YoY comparison, budget planning |

Full 5-agent demo session: **~$0.03 total**.

---

## Screenshots

> _Screenshots of the running application go here._

| View | Description |
|:-----|:------------|
| Dashboard | KPI cards, revenue timeseries, channel breakdown |
| Campaigns | Campaign list with status, budget, ROAS, pause/resume |
| Agents | Chat interface with agent activity log and recommendations |
| Funnel | Conversion funnel visualization with device/source breakdown |
| Customers | Segment breakdown, customer detail with purchase history |

---

## Project Structure

```
ai-marketing-agents/
  backend/
    app/
      agents/          # LangGraph agents + supervisor
      tools/           # Agent tools (DB queries, actions)
      routers/         # FastAPI REST endpoints
      services/        # Business logic / DB queries
      models/          # SQLAlchemy ORM models
      seed/            # Data seeding scripts
      config.py        # Settings (Bedrock, DB, ChromaDB)
      database.py      # Async + sync engine setup
      main.py          # FastAPI application entry
  frontend/
    src/
      pages/           # React pages (Dashboard, Agents, Campaigns, Funnel, Customers)
      api/             # Axios client
      types/           # TypeScript interfaces
  n8n/                 # n8n workflow JSON
  data/                # Raw JSON seed data
  chroma_db/           # ChromaDB persistent storage
  docs/                # This documentation
```

---

## Documentation Index

| Document | Description |
|:---------|:------------|
| [Architecture](./architecture.md) | System architecture, data flow, ERD, API endpoints, WebSocket protocol |
| [AI Agents](./agents.md) | Agent specs, orchestration flow, tool reference, cost breakdown |
| [Data Model](./data-model.md) | Full ERD with columns, sample data, seeding strategy, API source mapping |
| [API Reference](./api-reference.md) | Every endpoint with request/response schemas, curl examples |
| [n8n Integration](./n8n-integration.md) | Workflow diagrams, scheduled runs, multi-agent chaining |
| [Demo Guide](./demo-guide.md) | 5 demo scenarios, talking points, interview Q&A |

---

## Environment

AWS Bedrock credentials are stored in `.env` (not committed). PostgreSQL runs locally on port 5432. See `backend/app/config.py` for all configuration settings.

## License

Internal project -- not for public distribution.
