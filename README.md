# 🧠 AI Marketing Intelligence Platform

<div align="center">

**A production-grade multi-agent AI system that autonomously optimizes marketing performance for B2C eCommerce.**

Built with LangGraph • AWS Bedrock (Claude) • FastAPI • React • PostgreSQL • n8n • ChromaDB

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2-FF6B35?logo=data:image/svg+xml;base64,&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![AWS Bedrock](https://img.shields.io/badge/AWS_Bedrock-Claude-FF9900?logo=amazonaws&logoColor=white)](https://aws.amazon.com/bedrock/)
[![n8n](https://img.shields.io/badge/n8n-Workflows-EA4B71?logo=n8n&logoColor=white)](https://n8n.io)

[Live Demo](#quick-start) • [Documentation](docs/project-overview.html) • [API Reference](http://localhost:8000/docs) • [Architecture](#architecture)

</div>

---

## 🎯 What This Does

Traditional marketing analytics tells you **what happened**. This platform tells you **why it happened, what to do about it, and executes the fix** — all powered by 5 specialized AI agents.

| Traditional Analytics | This Platform |
|---|---|
| Dashboard shows CPA spiked | Agent detects spike in real-time, identifies root cause (creative fatigue, audience saturation), and pauses the campaign |
| Weekly budget reallocation meeting | Continuous ROAS analysis, shifts budget from underperforming to high-performing channels automatically |
| Static customer segments | Dynamic micro-segments with RAG-powered product recommendations per customer profile |
| A/B test results after 2 weeks | Funnel analysis by device/source identifies exactly where and why customers drop off |
| Manual seasonal planning | Forecast agent models historical patterns and recommends budgets for upcoming holidays |

---

## 🏗️ Architecture

```
┌───────────────���─────────────────────────────────────────────┐
│                    REACT DASHBOARD                           │
│  Dashboard │ Campaigns │ AI Agents │ Funnel │ Customers     │
│  KPI Cards │ Charts    │ Chat+RAG  │ Viz    │ Segments      │
└────────────────────────┬────────────────────────────────────┘
                         │ REST API + WebSocket
┌────────────────────────▼───────────────────────────��────────┐
│                 FASTAPI + LANGGRAPH                          │
│                                                              │
│  25+ Endpoints         Supervisor (Haiku Router)            │
│                     ┌─────────┬──────────┬────────┐         │
│                     │ Budget  │ Health   │Customer│         │
│                     │ (Haiku) │ (Haiku)  │(Sonnet)│         │
│                     ├─────────┼──────────┼────────┤         │
│                     │ Funnel  │ Forecast │        │         │
│                     │ (Haiku) │ (Haiku)  │        │         │
│                     └─────────┴──────────┴────────┘         │
│  AI Governance: PII Detection │ Guardrails │ Audit Trail    │
│  n8n Integration: 3 Active Workflows                        │
└──────────┬──────────────────────────────────┬───────────────┘
           │                                  │
    ┌──────▼──────┐                   ┌───────▼───────┐
    │ PostgreSQL  │                   │   ChromaDB    │
    │ 10 tables   │                   │ 30 products   │
    │ 30K+ rows   │                   │ Vector RAG    │
    └─────────────┘                   └───────────────┘
```

---

## 🤖 The 5 AI Agents

| Agent | Model | Cost/Query | What It Does |
|---|---|---|---|
| **Budget Optimizer** | Haiku | $0.003 | Analyzes ROAS across channels, recommends specific dollar-amount reallocations |
| **Campaign Health** | Haiku | $0.003 | Detects CPA spikes, CTR drops, creative fatigue vs 30-day baselines |
| **Customer Intel** | Sonnet | $0.016 | RAG-powered customer profiles, gift buyer analysis, product recommendations |
| **Funnel Analyst** | Haiku | $0.002 | Conversion funnel drop-off analysis segmented by device and traffic source |
| **Forecaster** | Haiku | $0.003 | Seasonal demand modeling, holiday budget recommendations based on YoY data |

**Supervisor Pattern**: A LangGraph `StateGraph` routes each query to the best agent using Haiku classification (~$0.0002). Total cost per full demo: **~$0.03**.

---

## 🔄 n8n Workflows (3 Active)

| Workflow | Trigger | What It Does |
|---|---|---|
| **Campaign Action Handler** | Webhook (on recommendation approval) | Executes actions on Google Ads / Meta / Klaviyo APIs |
| **Scheduled Health Monitor** | Cron (every hour) | Automatically scans campaigns for anomalies |
| **Alert Pipeline** | Webhook (on anomaly detection) | Routes alerts by severity — critical → Slack, medium → email |

---

## 🛡️ AI Governance

- **PII Detection** — Scans all user input for emails, phones, SSN, credit cards. Redacts before LLM processing.
- **Guardrails** — Budget changes >$5K blocked, >$1K requires approval, destructive actions blocked.
- **Full Audit Trail** — Every AI query, response, PII detection, guardrail check logged with actor, timestamp, cost.
- **Compliance** — GDPR, CCPA, EU AI Act (Article 14), Dubai AI Ethics Principles.

---

## 📊 Data Sources

50,000+ records mimicking real marketing API responses:

| Source | API | Records | Tables Fed |
|---|---|---|---|
| Google Analytics (GA4) | GA4 Data API | 35,720 | customer_events, channel_daily_summary |
| Google Ads | Google Ads API v16 | 2,435 | campaigns, daily_campaign_metrics |
| Meta Marketing | Meta Marketing API v19 | 4,875 | campaigns, daily_campaign_metrics |
| Klaviyo | Klaviyo API v3 | 143 | campaigns, channel_daily_summary |

---

## 🚀 Quick Start

```bash
# 1. Clone and setup
git clone https://github.com/Abhishekn1947/Agentic-marketing.git
cd Agentic-marketing
cp .env.example .env   # Add your AWS Bedrock credentials

# 2. Install backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 3. Setup database (PostgreSQL must be running)
createdb marketing_intelligence
python -m backend.app.seed.seed_all

# 4. Install frontend
cd frontend && npm install && cd ..

# 5. Start everything
python -m uvicorn backend.app.main:app --port 8000  # Backend
cd frontend && npm run dev                           # Frontend (separate terminal)
n8n start                                            # n8n (separate terminal)
```

**URLs:**
- 🖥️ Dashboard: http://localhost:5173
- 📡 API Docs: http://localhost:8000/docs
- 🔄 n8n: http://localhost:5678
- 📖 Project Doc: Open `docs/project-overview.html`

---

## 🧪 Demo Scenarios

Try these in the AI Agents chat:

| Query | Agent | What Happens |
|---|---|---|
| "How should I reallocate my budget?" | Budget | Analyzes ROAS across 5 channels, recommends specific $ shifts |
| "Any campaigns with issues?" | Health | Finds the seeded CPA anomaly on Meta Prospecting (255% spike) |
| "Tell me about our gift buyer segment" | Customer | RAG search over 30 products, personalized recommendations |
| "Where are we losing customers?" | Funnel | Identifies 40.9% drop-off at product view, segments by device |
| "What budget for Mother's Day?" | Forecast | Models 3.2x seasonal spike, recommends $45K over 14 days |

---

## 🛠️ Tech Stack & Rationale

| Technology | Why This Over Alternatives |
|---|---|
| **LangGraph** | Fine-grained control over state transitions and conditional routing. CrewAI is higher-level but less flexible for our supervisor→agent pattern. |
| **AWS Bedrock** | Enterprise reliability, no rate limits, IAM integration. Direct Anthropic API has stricter rate limits. |
| **Haiku for 4 agents** | Sufficient for structured data analysis at $0.003/query. Sonnet only where RAG reasoning demands it. |
| **PostgreSQL** | Production realism, concurrent access, JSON columns. SQLite can't handle concurrent agent tool queries. |
| **ChromaDB** | Embedded vector store, no server needed. Pinecone/Weaviate overkill for 30 products. |
| **n8n** | Self-hosted, open source, visual workflows. Central to Printerpix's existing AI infrastructure. |
| **FastAPI** | Async, auto-generates OpenAPI/Swagger docs, WebSocket support built-in. |

---

## 📁 Project Structure

```
├── backend/
│   └── app/
│       ├── agents/         # LangGraph supervisor + 5 agents + activity bus
│       ├── tools/          # 17 agent tools (SQL queries, ChromaDB RAG)
│       ├── routers/        # FastAPI endpoints (25+)
│       ├── services/       # Business logic, governance, n8n, recommendations
│       ├── models/         # SQLAlchemy ORM (10 tables)
│       └── seed/           # Data generation (50K+ records)
├── frontend/
│   └── src/
│       ├── pages/          # Dashboard, Campaigns, Agents, Funnel, Customers
│       ├── styles/         # Tailwind + custom CSS
│       ├── api/            # Axios client
│       └── types/          # TypeScript interfaces
├── data/
│   └── api_sources/        # 50K+ records mimicking GA4, Google Ads, Meta, Klaviyo
├── docs/
│   ├── project-overview.html  # Comprehensive project documentation
│   ├── architecture.md
│   ├── agents.md
│   └── ...
├── n8n/                    # Workflow JSON exports
├── .env.example            # Environment template
└── requirements.txt
```

---

## 📈 API Endpoints (25+)

Full Swagger documentation at `http://localhost:8000/docs`

| Category | Endpoints | Description |
|---|---|---|
| Dashboard | 2 | KPIs, revenue timeseries |
| Campaigns | 3 | List, detail, status update |
| Channels | 2 | Summary, timeseries |
| Funnel | 2 | Overview, device/source breakdown |
| Customers | 2 | Segments, individual profiles |
| AI Agents | 6 | Chat, conversations, recommendations, activity |
| n8n | 4 | Status, trigger, webhook, activate |
| Governance | 5 | Summary, audit logs, PII check, guardrails |
| System | 1 | Health check |
| WebSocket | 1 | Real-time agent activity stream |

---

<div align="center">

**Built for the Printerpix AI Agent Systems Engineer interview**

Cost per demo: ~$0.03 • 5 AI agents • 25+ endpoints • 50K+ data records • 3 n8n workflows • Full governance

</div>
