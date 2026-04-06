"""
AI Governance & Audit Log Endpoints.

Provides transparency, compliance tracking, PII detection,
guardrail enforcement, and audit trails for all AI operations.

Compliance: GDPR, CCPA, EU AI Act (Article 14 — human oversight),
Dubai AI Ethics Principles (transparency, accountability, fairness).
"""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.services import governance_service

router = APIRouter(prefix="/api/governance", tags=["AI Governance & Audit"])


class PIICheckRequest(BaseModel):
    text: str = Field(..., description="Text to scan for PII")

class GuardrailCheckRequest(BaseModel):
    action: str = Field(..., description="Action to validate", examples=["adjust_budget"])
    params: dict = Field(default={}, description="Action parameters", examples=[{"amount": 2000}])


@router.get(
    "/summary",
    summary="Governance dashboard metrics",
    description="""
Returns a summary of AI governance health:
- Total audit events and today's count
- PII detection count (how many times PII was found and redacted)
- Guardrail trigger count (how many actions were blocked/flagged)
- AI cost tracking (total + today vs daily limit)
- Risk distribution (low/medium/high/critical)
- Active compliance frameworks
    """,
)
async def governance_summary(db: AsyncSession = Depends(get_db)):
    return await governance_service.get_governance_summary(db)


@router.get(
    "/audit-logs",
    summary="Get audit trail",
    description="""
Returns the full audit trail of AI operations. Every AI query, recommendation,
data access, PII detection, and guardrail check is logged here.

**Event types:** ai_query, recommendation, data_access, pii_check, guardrail, approval, n8n_trigger

**Compliance:** EU AI Act Article 14 requires that AI systems used in high-risk contexts
maintain logs of their operation. This endpoint provides that audit trail.
    """,
)
async def get_audit_logs(
    limit: int = Query(100, description="Max entries to return"),
    event_type: str = Query(None, description="Filter by event type"),
    db: AsyncSession = Depends(get_db),
):
    return await governance_service.get_audit_logs(db, limit, event_type)


@router.post(
    "/check-pii",
    summary="Scan text for PII",
    description="""
Scans input text for Personally Identifiable Information (PII):
- Email addresses
- Phone numbers
- Social Security Numbers
- Credit card numbers
- IP addresses
- Name patterns (Mr./Mrs./Dr. + Name)

Returns the detected PII types and a redacted version of the text.
**GDPR/CCPA compliance:** PII is redacted before being sent to any LLM.
    """,
)
async def check_pii(body: PIICheckRequest):
    result = governance_service.detect_pii(body.text)
    # Log the check
    await governance_service.log_audit(
        event_type="pii_check",
        actor="user",
        action="PII scan requested",
        detail=f"Scanned {result['original_length']} chars, found {len(result['fields'])} PII types",
        pii_detected=result["detected"],
        pii_fields=result["fields"],
        risk_level="high" if result["detected"] else "low",
    )
    return result


@router.post(
    "/check-guardrails",
    summary="Validate action against guardrails",
    description="""
Checks if a proposed action passes all guardrail rules before execution.

**Active guardrails:**
- Max budget change: $5,000 per action
- Approval required above: $1,000
- Max campaigns paused per day: 3
- Max AI cost per session: $0.50
- Blocked actions without approval: delete_campaign, remove_customer_data
- Max daily AI cost: $5.00

**EU AI Act compliance:** Article 14 requires human oversight for significant decisions.
Our guardrails enforce this by requiring approval for high-impact actions.
    """,
)
async def check_guardrails(body: GuardrailCheckRequest):
    result = governance_service.check_guardrails(body.action, body.params)
    await governance_service.log_audit(
        event_type="guardrail",
        actor="system",
        action=f"Guardrail check: {body.action}",
        detail=f"Passed: {result['passed']}, Violations: {len(result['violations'])}",
        guardrail_triggered=not result["passed"],
        guardrail_rule=result["violations"][0]["rule"] if result["violations"] else None,
        risk_level="high" if not result["passed"] else "low",
    )
    return result


@router.get(
    "/guardrails",
    summary="List active guardrails",
    description="Returns all currently active guardrail rules and their thresholds.",
)
async def list_guardrails():
    return {
        "guardrails": governance_service.GUARDRAILS,
        "compliance_frameworks": ["GDPR", "CCPA", "EU AI Act", "Dubai AI Ethics Principles"],
        "principles": {
            "transparency": "All AI decisions logged with full reasoning chain",
            "human_oversight": "Budget changes above $1,000 require human approval",
            "data_minimization": "PII redacted before LLM processing",
            "fairness": "Agent recommendations tracked for segment bias",
            "accountability": "Complete audit trail with actor, timestamp, and outcome",
            "cost_control": "Daily AI spend capped at $5.00 with per-session limits",
        },
    }
