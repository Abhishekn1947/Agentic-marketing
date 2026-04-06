# Printerpix AI Marketing Intelligence Platform

## Project Overview

A production-grade, LangGraph-based multi-agent system that connects to eCommerce analytics and autonomously optimizes marketing performance for a B2C personalized gifting platform.

---

## The Core Problem AI Solves in Marketing Analytics

Traditional analytics (GA, Tableau) answers **"what happened?"** — dashboards, charts, reports. A marketing team currently operates like this:

1. **Manual** — A person opens GA, sees CPA spiked on Google Ads yesterday
2. **Reactive** — They notice it hours or days late
3. **Siloed** — They check one channel at a time, miss cross-channel effects
4. **Action gap** — Even after spotting the problem, they manually adjust bids, pause creatives, reallocate budget
5. **No reasoning** — Dashboards show correlation, not causation. "CPA went up" but WHY?

**AI closes every one of these gaps:**

| Traditional Analytics | AI-Powered Analytics |
|---|---|
| Shows CPA spiked | Detects spike in real-time, identifies cause (creative fatigue, audience saturation, competitor bid war), and adjusts bids automatically |
| Shows funnel drop-off at checkout | Reasons through drop-off patterns by segment, triggers personalized recovery (email, retarget, discount) per customer |
| Weekly budget reallocation meeting | Continuous marginal ROAS calculation, shifts budget from underperforming channels to high-performing ones in real-time |
| Static customer segments (new/returning) | Dynamic micro-segments based on behavior reasoning — e.g., "gift buyer who browses blankets before holidays, responds to email, ignores push" |
| A/B test results after 2 weeks | Bayesian analysis detects winner in 3 days, auto-promotes winning variant, generates new test hypotheses |

---

## Architecture (3 Layers)

```
+-----------------------------------------------------------+
|                    REACT DASHBOARD                         |
|  Campaign overview - Agent activity log - Chat interface   |
|  Real-time metrics - Agent recommendations - Approvals     |
+-----------------------------+-----------------------------+
                              | REST + WebSocket
+-----------------------------v-----------------------------+
|                FASTAPI ORCHESTRATION LAYER                  |
|                                                             |
|  Endpoints:          LangGraph Supervisor                   |
|  /analyze            routes to specialized agents           |
|  /optimize                                                  |
|  /personalize        +-----------+ +-----------+ +--------+ |
|  /forecast           | Budget    | | Creative  | |Customer| |
|  /chat               | Agent     | | Agent     | | Agent  | |
|                      +-----+-----+ +-----+-----+ +---+----+ |
|                            |              |           |      |
|                      +-----v--------------v-----------v----+ |
|                      |            TOOL LAYER               | |
|                      |  query_analytics()  adjust_bid()    | |
|                      |  get_customer_profile()             | |
|                      |  pause_campaign()   send_alert()    | |
|                      |  run_ab_test()  forecast_demand()   | |
|                      +-----+-------------------------------+ |
+----------------------------+--------------------------------+
                             |
+----------------------------v--------------------------------+
|                       DATA LAYER                             |
|  SQLite: orders, customers, campaigns, ad_spend, events      |
|  Vector store (ChromaDB): product catalog for RAG            |
|  Seed data: realistic B2C eCommerce dataset                  |
+-------------------------------------------------------------+
```

---

## The 5 Agents

### 1. Budget Optimization Agent

- **Input**: "How should I allocate my $10K daily budget across channels?"
- **Reasoning**: Pulls ROAS by channel (Google, Meta, Email, Affiliate), calculates marginal return curves, identifies diminishing returns thresholds
- **Output**: "Shift $2K from Meta prospecting (ROAS dropped to 1.8x) to Google Shopping (ROAS at 5.2x, not yet saturated). Estimated impact: +$4,200 daily revenue"
- **Action**: Can execute the reallocation via tool calls (with human approval gate)

### 2. Campaign Health Agent (Anomaly Detection)

- **Input**: Scheduled scan every hour OR triggered by metric threshold
- **Reasoning**: Compares today's CPA/CTR/CVR against 7-day rolling average. If anomaly detected, investigates root cause — checks creative performance, audience overlap, landing page speed, competitor activity
- **Output**: "ALERT: Google Search CPA up 40% since 2pm. Root cause: top 3 keywords have creative fatigue (CTR dropped from 3.2% to 1.8% over 5 days). Recommendation: rotate ad copy, pause lowest CTR variant"
- **Action**: Can pause underperforming creatives, flag for human review

### 3. Customer Intelligence Agent (Personalization)

- **Input**: Customer ID or segment query
- **Reasoning**: RAG over customer purchase history + browsing behavior + product catalog. Reasons about purchase patterns, gift-giving occasions, price sensitivity, channel preference
- **Output**: "Customer #4521: Gift buyer (3 orders, all shipped to different addresses). Last purchase: photo blanket for Mother's Day. Approaching Father's Day — recommend: canvas prints, custom mugs. Preferred channel: email (opened 80%, never clicks push). Predicted AOV: $45"
- **Action**: Can trigger personalized email campaign, update customer segment

### 4. Funnel Analysis Agent

- **Input**: "Why did conversion rate drop this week?"
- **Reasoning**: Multi-step analysis — pulls funnel data by stage, segments by traffic source/device/geo, identifies where drop-off increased, cross-references with recent changes (new landing page? price change? shipping cost update?)
- **Output**: "CVR dropped 15% on mobile from Meta traffic. Cause: new landing page loads 2.3s slower on mobile (added high-res hero image Tuesday). Desktop unaffected. Fix: compress images or lazy-load. Estimated recovery: $8K/week"

### 5. Forecasting & Planning Agent

- **Input**: "What should our marketing budget be for Mother's Day?"
- **Reasoning**: Pulls historical seasonal data, calculates YoY growth rates, factors in current CAC trends, models expected demand curve
- **Output**: "Based on last 2 years: Mother's Day week drives 3.2x baseline revenue. Recommend starting ramp 2 weeks before. Budget: $45K over 14 days (front-loaded). Expected ROAS: 4.1x. Top products: photo books (42% of seasonal revenue), blankets (28%)"

---

## What Makes This Production-Level

- **Guardrails**: Budget agent cannot exceed daily spend cap. All actions above a threshold require human approval
- **Observability**: Every agent decision logged with reasoning chain, input data, confidence score
- **Circuit breakers**: If agent makes 3 bad recommendations in a row (measured by outcome), escalate to human
- **RAG**: Product catalog + campaign history in vector store for grounded recommendations
- **Multi-agent coordination**: Supervisor routes complex queries to multiple agents. Example: "Why is ROAS dropping?" might need Campaign Health + Funnel Analysis + Budget agents working together
- **Chat interface**: Marketing team can ask natural language questions, agents respond with data-backed analysis

---

## Data Model (Seeded with Realistic B2C Data)

| Table | Records | Description |
|---|---|---|
| customers | 10,000 | Purchase history, segments, LTV scores |
| orders | 50,000 | 12 months of orders with seasonal patterns |
| products | 200 | Photo books, blankets, mugs, canvas, cards |
| campaigns | 50 | Across Google, Meta, Email, Affiliate channels |
| daily_metrics | ~18,000 | ROAS, CPA, CTR, CVR, AOV by campaign by day |
| events | 200,000+ | Customer browsing, cart, purchase events |

---

## Tech Stack

| Component | Technology |
|---|---|
| Backend | Python + FastAPI |
| Agent Orchestration | LangGraph (multi-agent with supervisor) |
| LLM | Claude via AWS Bedrock |
| Vector Store | ChromaDB (product catalog RAG) |
| Database | SQLite (analytics data) |
| Frontend | React (dashboard) |
| Deployment | Docker (single docker compose up) |

---

## Why This Project Demonstrates Interview Readiness

1. **It is the job** — The JD says "marketing agents that optimize ad spend, personalize gifting, execute e-commerce workflows." This project IS that.
2. **Not a chatbot** — Agents take actions (adjust bids, trigger campaigns, pause creatives). They reason, not just respond.
3. **Multi-agent orchestration** — Supervisor pattern with LangGraph, exactly what the role requires.
4. **Domain fluency** — Every agent speaks marketing (ROAS, CPA, AOV, funnel, attribution). Demonstrates understanding of the business, not just the technology.
5. **Production signals** — Guardrails, logging, approval gates, circuit breakers. Shows thinking beyond demos.
6. **Walkthrough-ready** — Open the dashboard, ask "Why is ROAS dropping on Meta?", and watch the agents reason through it live.
