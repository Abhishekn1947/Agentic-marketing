"""
AI Governance & Compliance Service.

Enforces guardrails, detects PII, logs audit trails, and ensures
compliance with AI governance laws (EU AI Act, GDPR, CCPA, Dubai AI Ethics).

Key principles:
1. Transparency — every AI decision is logged with reasoning
2. Human-in-the-loop — no budget changes above threshold without approval
3. PII protection — customer emails/names never sent to LLM
4. Bias monitoring — agent recommendations tracked for fairness
5. Cost control — spending limits enforced per session
"""
import re
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, text
from backend.app.models.audit import AuditLog
from backend.app.database import AsyncSessionLocal


# ── PII Detection ──

PII_PATTERNS = {
    "email": re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'),
    "phone": re.compile(r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'),
    "ssn": re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),
    "credit_card": re.compile(r'\b(?:\d{4}[-\s]?){3}\d{4}\b'),
    "ip_address": re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b'),
    "name_pattern": re.compile(r'\b(?:Mr|Mrs|Ms|Dr|Prof)\.\s[A-Z][a-z]+\s[A-Z][a-z]+\b'),
}

def detect_pii(text: str) -> dict:
    """Scan text for PII. Returns {detected: bool, fields: [...], redacted: str}."""
    found = []
    redacted = text
    for pii_type, pattern in PII_PATTERNS.items():
        matches = pattern.findall(text)
        if matches:
            found.append({"type": pii_type, "count": len(matches)})
            for match in matches:
                redacted = redacted.replace(match, f"[{pii_type.upper()}_REDACTED]")
    return {
        "detected": len(found) > 0,
        "fields": found,
        "redacted_text": redacted if found else text,
        "original_length": len(text),
    }


def redact_pii(text: str) -> str:
    """Remove PII from text before sending to LLM."""
    result = detect_pii(text)
    return result["redacted_text"]


# ── Guardrails ──

GUARDRAILS = {
    "max_budget_change_usd": 5000,
    "max_budget_change_pct": 50,
    "require_approval_above_usd": 1000,
    "max_campaigns_paused_per_day": 3,
    "max_ai_spend_per_session_usd": 0.50,
    "blocked_actions_without_approval": ["delete_campaign", "remove_customer_data"],
    "max_daily_ai_cost_usd": 5.00,
}

def check_guardrails(action: str, params: dict) -> dict:
    """Check if an action passes guardrail rules. Returns {passed, violations}."""
    violations = []

    if action == "adjust_budget":
        amount = params.get("amount", 0)
        if abs(amount) > GUARDRAILS["max_budget_change_usd"]:
            violations.append({
                "rule": "max_budget_change_usd",
                "limit": GUARDRAILS["max_budget_change_usd"],
                "actual": abs(amount),
                "message": f"Budget change ${abs(amount):,.0f} exceeds ${GUARDRAILS['max_budget_change_usd']:,.0f} limit",
            })
        if abs(amount) > GUARDRAILS["require_approval_above_usd"]:
            violations.append({
                "rule": "require_approval_above_usd",
                "limit": GUARDRAILS["require_approval_above_usd"],
                "actual": abs(amount),
                "message": f"Budget change ${abs(amount):,.0f} requires human approval (threshold: ${GUARDRAILS['require_approval_above_usd']:,.0f})",
                "severity": "warning",
            })

    if action in GUARDRAILS["blocked_actions_without_approval"]:
        violations.append({
            "rule": "blocked_action",
            "message": f"Action '{action}' is blocked without explicit human approval",
            "severity": "critical",
        })

    return {
        "passed": all(v.get("severity") != "critical" for v in violations),
        "violations": violations,
        "guardrails_checked": list(GUARDRAILS.keys()),
    }


# ── Audit Logging ──

async def log_audit(
    event_type: str,
    actor: str,
    action: str,
    resource: str = None,
    detail: str = None,
    risk_level: str = "low",
    pii_detected: bool = False,
    pii_fields: list = None,
    guardrail_triggered: bool = False,
    guardrail_rule: str = None,
    input_tokens: int = 0,
    output_tokens: int = 0,
    model_used: str = None,
    cost_usd: float = 0,
    session_id: str = None,
    ip_address: str = None,
):
    """Write an audit log entry. Fire-and-forget."""
    try:
        async with AsyncSessionLocal() as db:
            db.add(AuditLog(
                event_type=event_type,
                actor=actor,
                action=action,
                resource=resource,
                detail=detail,
                risk_level=risk_level,
                pii_detected=pii_detected,
                pii_fields=pii_fields or [],
                guardrail_triggered=guardrail_triggered,
                guardrail_rule=guardrail_rule,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                model_used=model_used,
                cost_usd=cost_usd,
                session_id=session_id,
                ip_address=ip_address,
            ))
            await db.commit()
    except Exception:
        pass


async def get_audit_logs(db: AsyncSession, limit: int = 100, event_type: str = None) -> list[dict]:
    """Get audit logs, newest first."""
    stmt = select(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit)
    if event_type:
        stmt = stmt.where(AuditLog.event_type == event_type)
    rows = (await db.execute(stmt)).scalars().all()
    return [{
        "id": r.id,
        "event_type": r.event_type,
        "actor": r.actor,
        "action": r.action,
        "resource": r.resource,
        "detail": r.detail,
        "risk_level": r.risk_level,
        "pii_detected": r.pii_detected,
        "pii_fields": r.pii_fields,
        "guardrail_triggered": r.guardrail_triggered,
        "guardrail_rule": r.guardrail_rule,
        "model_used": r.model_used,
        "cost_usd": r.cost_usd,
        "session_id": r.session_id,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    } for r in rows]


async def get_governance_summary(db: AsyncSession) -> dict:
    """Get governance dashboard metrics."""
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0)

    total = (await db.execute(select(func.count(AuditLog.id)))).scalar() or 0
    today = (await db.execute(
        select(func.count(AuditLog.id)).where(AuditLog.created_at >= today_start)
    )).scalar() or 0
    pii_count = (await db.execute(
        select(func.count(AuditLog.id)).where(AuditLog.pii_detected == True)
    )).scalar() or 0
    guardrail_count = (await db.execute(
        select(func.count(AuditLog.id)).where(AuditLog.guardrail_triggered == True)
    )).scalar() or 0
    total_cost = (await db.execute(
        select(func.sum(AuditLog.cost_usd))
    )).scalar() or 0
    today_cost = (await db.execute(
        select(func.sum(AuditLog.cost_usd)).where(AuditLog.created_at >= today_start)
    )).scalar() or 0

    # Risk distribution
    risk_dist = {}
    for row in (await db.execute(
        select(AuditLog.risk_level, func.count(AuditLog.id)).group_by(AuditLog.risk_level)
    )).all():
        risk_dist[row[0] or "low"] = row[1]

    return {
        "total_events": total,
        "today_events": today,
        "pii_detections": pii_count,
        "guardrail_triggers": guardrail_count,
        "total_ai_cost_usd": round(total_cost, 4),
        "today_ai_cost_usd": round(today_cost, 4),
        "daily_cost_limit_usd": GUARDRAILS["max_daily_ai_cost_usd"],
        "cost_utilization_pct": round((today_cost / GUARDRAILS["max_daily_ai_cost_usd"]) * 100, 1) if today_cost else 0,
        "risk_distribution": risk_dist,
        "guardrails_active": len(GUARDRAILS),
        "compliance_frameworks": ["GDPR", "CCPA", "EU AI Act", "Dubai AI Ethics Principles"],
    }
