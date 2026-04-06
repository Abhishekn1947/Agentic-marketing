"""
Agent Orchestration Endpoints — Multi-agent AI marketing intelligence.
"""
import asyncio
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_core.messages import HumanMessage

from backend.app.agents.supervisor import supervisor
from backend.app.agents.activity_bus import activity_bus
from backend.app.database import get_db
from backend.app.models.conversation import Conversation
from backend.app.services import recommendation_service

router = APIRouter(prefix="/api/agents", tags=["AI Agents"])
_executor = ThreadPoolExecutor(max_workers=4)


# ── Schemas ──

class ChatRequest(BaseModel):
    message: str = Field(..., description="The user's question or command")
    session_id: Optional[str] = Field(None, description="Session ID for conversation history")

class ChatResponse(BaseModel):
    response: str = Field(..., description="Agent's markdown-formatted analysis")
    agent_used: str = Field(..., description="Which specialist agent handled the query")
    tools_called: list[str] = Field(default=[], description="Tools the agent queried")
    session_id: str = Field(..., description="Session ID for this conversation")

class ConversationMessage(BaseModel):
    role: str
    content: str
    agent_used: Optional[str] = None
    tools_called: Optional[list[str]] = None
    created_at: str

class ConversationSession(BaseModel):
    session_id: str
    first_message: str
    message_count: int
    last_active: str

class RecommendationAction(BaseModel):
    status: str = Field(..., description="'approved' or 'rejected'")
    note: Optional[str] = Field(None, description="Optional note explaining the decision")


# ── Chat ──

def _run_supervisor(message: str) -> dict:
    return supervisor.invoke({
        "messages": [HumanMessage(content=message)],
        "next_agent": "",
        "agent_name": "",
        "tools_called": [],
    })


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Chat with AI Marketing Agents",
    description="""
Send a natural language query and receive analysis from the appropriate specialist agent.
The supervisor routes to: **budget**, **campaign_health**, **customer**, **funnel**, or **forecast**.
    """,
)
async def agent_chat(body: ChatRequest, db: AsyncSession = Depends(get_db)):
    session_id = body.session_id or str(uuid.uuid4())[:12]
    loop = asyncio.get_event_loop()

    # PII check on user input
    from backend.app.services import governance_service
    import asyncio as _asyncio
    pii_result = governance_service.detect_pii(body.message)
    safe_message = pii_result["redacted_text"]  # Use redacted version for LLM

    # Audit: log the query
    _asyncio.create_task(governance_service.log_audit(
        event_type="ai_query",
        actor="user",
        action=f"Chat query to AI agents",
        resource="agents/chat",
        detail=safe_message[:200],
        pii_detected=pii_result["detected"],
        pii_fields=pii_result["fields"],
        risk_level="medium" if pii_result["detected"] else "low",
        session_id=session_id,
    ))

    await activity_bus.publish({
        "type": "routing",
        "detail": f"Analyzing: {safe_message[:80]}..." + (" [PII redacted]" if pii_result["detected"] else ""),
    })

    db.add(Conversation(session_id=session_id, role="user", content=body.message))
    await db.commit()

    try:
        result = await loop.run_in_executor(_executor, _run_supervisor, safe_message)

        agent_used = result.get("agent_name", "unknown")
        tools_called = result.get("tools_called", [])

        # Publish agent selection + tools in one batch
        await activity_bus.publish({
            "type": "agent_selected", "agent": agent_used,
            "detail": f"Routed to {agent_used} agent",
        })

        messages = result.get("messages", [])
        response_text = ""
        for msg in reversed(messages):
            if hasattr(msg, "content") and isinstance(msg.content, str) and msg.content:
                response_text = msg.content
                break

        if not response_text:
            response_text = "I analyzed the data but couldn't generate a response. Please try rephrasing."

        if tools_called:
            await activity_bus.publish({
                "type": "tools_used", "agent": agent_used,
                "tools": tools_called,
                "detail": f"Used: {', '.join(set(tools_called))}",
            })

        await activity_bus.publish({
            "type": "response_complete", "agent": agent_used,
            "detail": f"{agent_used} completed",
        })

        db.add(Conversation(
            session_id=session_id, role="agent", content=response_text,
            agent_used=agent_used, tools_called=tools_called,
        ))
        await db.commit()

        # Audit: log agent response
        model = "sonnet" if agent_used == "customer" else "haiku"
        cost = 0.016 if model == "sonnet" else 0.003
        _asyncio.create_task(governance_service.log_audit(
            event_type="ai_query",
            actor=f"agent:{agent_used}",
            action=f"Agent response generated",
            resource=f"agent/{agent_used}",
            detail=f"Tools: {tools_called}. Response: {response_text[:100]}",
            model_used=model,
            cost_usd=cost,
            session_id=session_id,
        ))

        return ChatResponse(
            response=response_text, agent_used=agent_used,
            tools_called=tools_called, session_id=session_id,
        )

    except Exception as e:
        await activity_bus.publish({"type": "error", "detail": f"Error: {str(e)[:150]}"})
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")


# ── Conversations ──

@router.get("/conversations", response_model=list[ConversationSession],
    summary="List conversation sessions")
async def list_conversations(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import func, case
    stmt = (
        select(
            Conversation.session_id,
            func.min(case((Conversation.role == "user", Conversation.content), else_=None)).label("first_message"),
            func.count(Conversation.id).label("message_count"),
            func.max(Conversation.created_at).label("last_active"),
        )
        .group_by(Conversation.session_id)
        .order_by(desc(func.max(Conversation.created_at)))
        .limit(50)
    )
    rows = (await db.execute(stmt)).all()
    return [
        ConversationSession(
            session_id=r.session_id,
            first_message=(r.first_message or "")[:100],
            message_count=r.message_count,
            last_active=r.last_active.isoformat() if r.last_active else "",
        ) for r in rows
    ]


@router.get("/activity",
    summary="Get recent agent activity log",
    description="Returns the last 50 agent activity events, persisted across page refreshes.")
async def get_activity_log(db: AsyncSession = Depends(get_db)):
    from backend.app.models.activity import AgentActivityLog
    stmt = select(AgentActivityLog).order_by(desc(AgentActivityLog.timestamp)).limit(50)
    rows = (await db.execute(stmt)).scalars().all()
    return [{
        "type": r.type,
        "agent": r.agent,
        "detail": r.detail,
        "tools": r.tools,
        "timestamp": r.timestamp.isoformat() if r.timestamp else "",
    } for r in reversed(rows)]  # reversed so oldest first


@router.get("/conversations/{session_id}", response_model=list[ConversationMessage],
    summary="Get conversation history")
async def get_conversation(session_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Conversation).where(Conversation.session_id == session_id).order_by(Conversation.created_at)
    rows = (await db.execute(stmt)).scalars().all()
    if not rows:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return [
        ConversationMessage(
            role=r.role, content=r.content, agent_used=r.agent_used,
            tools_called=r.tools_called,
            created_at=r.created_at.isoformat() if r.created_at else "",
        ) for r in rows
    ]


# ── Recommendations (AI-generated from live data) ──

@router.post(
    "/recommendations/generate",
    summary="Generate AI recommendations from live data",
    description="""
Analyzes current marketing data across all channels, campaigns, funnel, and customer segments.
Generates actionable recommendations with:
- **Reasoning**: Why this is recommended (backed by specific metrics)
- **Action**: Exactly what to do
- **Expected Outcome**: What happens if approved
- **Data Points**: Raw numbers supporting the recommendation

Each recommendation is assigned to the most relevant agent and stored in the database.
    """,
)
async def generate_recommendations(
    count: int = 5,
    db: AsyncSession = Depends(get_db),
):
    await activity_bus.publish({"type": "routing", "detail": "Generating AI recommendations from live data..."})
    try:
        recs = await recommendation_service.generate_recommendations(db, count)
        await activity_bus.publish({
            "type": "response_complete", "agent": "supervisor",
            "detail": f"Generated {len(recs)} recommendations (~$0.002 cost)",
        })
        return {
            "recommendations": recs,
            "meta": {
                "count": len(recs),
                "model": "Sonnet",
                "estimated_cost": "~$0.03",
                "data_sources": ["channel_daily_summary", "daily_campaign_metrics", "customer_events", "customers", "orders"],
                "note": "Analyzed 6 data dimensions (channels, campaigns, funnel, devices, segments, products) via aggregated SQL. ~1500 input tokens to Sonnet for grounded reasoning.",
            },
        }
    except Exception as e:
        await activity_bus.publish({"type": "error", "detail": f"Recommendation error: {str(e)[:150]}"})
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/recommendations",
    summary="Get all recommendations",
    description="""
Returns AI-generated recommendations with full reasoning chain:
- **reasoning**: Why this is recommended, citing specific metrics
- **action**: What exactly should be done
- **expected_outcome**: What will happen if approved
- **data_points**: Raw numbers backing the recommendation
    """,
)
async def get_recommendations(db: AsyncSession = Depends(get_db)):
    recs = await recommendation_service.get_recommendations(db)
    if not recs:
        # Return empty — user needs to generate first
        return []
    return recs


@router.put(
    "/recommendations/{rec_id}",
    summary="Approve or reject a recommendation",
    description="""
Updates the status of a recommendation. When **approved**, the expected_outcome describes what will happen.
Optionally include a note explaining the decision.
    """,
)
async def update_recommendation(
    body: RecommendationAction,
    rec_id: int = Path(..., description="Recommendation ID"),
    db: AsyncSession = Depends(get_db),
):
    if body.status not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Status must be 'approved' or 'rejected'")

    result = await recommendation_service.update_recommendation(db, rec_id, body.status, body.note)
    if not result:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    await activity_bus.publish({
        "type": "response_complete",
        "agent": "supervisor",
        "detail": f"Recommendation #{rec_id} {body.status}: {result['title'][:60]}",
    })

    # If approved, trigger n8n workflow to execute the action
    if body.status == "approved":
        from backend.app.services import n8n_service
        n8n_result = await n8n_service.trigger_webhook(
            action_type="execute_recommendation",
            campaign_name=result["title"][:80],
            platform="multi-channel",
            details={
                "recommendation_id": rec_id,
                "agent": result.get("agent", ""),
                "expected_outcome": result.get("expected_outcome", "")[:200],
            },
        )
        result["n8n_execution"] = n8n_result

    return result
