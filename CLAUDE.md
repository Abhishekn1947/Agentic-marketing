# AI Marketing Intelligence Platform

## Project Overview
Multi-agent AI marketing platform for B2C personalized gifting eCommerce. Uses AWS Bedrock (Claude Haiku/Sonnet) with LangGraph orchestration, PostgreSQL, FastAPI backend, React frontend, and n8n workflow automation.

## Quick Start

```bash
# 1. Seed database (run once)
source venv/bin/activate
python -m backend.app.seed.seed_all

# 2. Start backend (port 8000)
python -m uvicorn backend.app.main:app --port 8000

# 3. Start frontend (port 5173, separate terminal)
cd frontend && npm run dev

# 4. Start n8n (port 5678, optional, separate terminal)
n8n start
```

Open http://localhost:5173 for the dashboard.

## Architecture
```
React (Vite + Tailwind + Recharts) → FastAPI + LangGraph → PostgreSQL + ChromaDB
```

## Tech Stack
- **Backend**: Python 3.12, FastAPI, SQLAlchemy (async), LangGraph
- **AI**: AWS Bedrock — Haiku (4 agents + router), Sonnet (Customer Agent)
- **Database**: PostgreSQL 16 (marketing_intelligence), ChromaDB (product vectors)
- **Frontend**: React 19, TypeScript, Vite, Tailwind v4, Recharts
- **Automation**: n8n (workflow orchestration, scheduled agent runs)

## 5 AI Agents
1. **Budget Optimization** (Haiku) — ROAS analysis, channel budget reallocation
2. **Campaign Health** (Haiku) — Anomaly detection, CPA spikes, creative fatigue
3. **Customer Intelligence** (Sonnet) — Profiles, segmentation, product recommendations via RAG
4. **Funnel Analysis** (Haiku) — Conversion funnel drop-off analysis
5. **Forecasting** (Haiku) — Seasonal trends, budget planning

## Key Directories
- `backend/app/agents/` — LangGraph agents + supervisor
- `backend/app/tools/` — Agent tools (DB queries, actions)
- `backend/app/routers/` — FastAPI REST endpoints
- `backend/app/services/` — Business logic / DB queries
- `backend/app/seed/` — Data seeding scripts
- `frontend/src/pages/` — React pages (Dashboard, Agents, Campaigns, Funnel, Customers)
- `n8n/` — n8n workflow JSON for import

## Environment
AWS Bedrock credentials in `.env` (not committed). PostgreSQL runs locally on port 5432 with no password for user `abhis_m3`.

## Cost
~$0.03 per full 5-agent demo session.
