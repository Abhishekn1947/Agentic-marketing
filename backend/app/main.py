from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.routers import (
    dashboard,
    campaigns,
    channels,
    customers,
    funnel,
    agents,
    websocket,
    n8n_webhook,
    governance,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Server started")
    # Auto-activate n8n workflows on startup
    try:
        from backend.app.services import n8n_service
        result = await n8n_service.ensure_workflows_active()
        print(f"n8n workflows: {result}")
    except Exception as e:
        print(f"n8n init skipped: {e}")
    yield


app = FastAPI(
    title="AI Marketing Intelligence Platform",
    description="""
## Multi-Agent AI Marketing Analytics

A production-grade LangGraph-based multi-agent system for B2C eCommerce marketing optimization.

### Agents
- **Budget Optimization** — ROAS analysis, channel budget reallocation
- **Campaign Health** — Anomaly detection, CPA spikes, creative fatigue
- **Customer Intelligence** — RAG-powered profiles, segmentation, product recommendations
- **Funnel Analysis** — Conversion drop-off analysis by device/source
- **Forecasting** — Seasonal trends, holiday budget planning

### Data Sources
Google Analytics (GA4) | Google Ads API | Meta Marketing API | Klaviyo
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(campaigns.router)
app.include_router(channels.router)
app.include_router(customers.router)
app.include_router(funnel.router)
app.include_router(agents.router)
app.include_router(websocket.router)
app.include_router(n8n_webhook.router)
app.include_router(governance.router)


@app.get("/api/health", tags=["system"])
async def health_check():
    return {"status": "healthy"}
