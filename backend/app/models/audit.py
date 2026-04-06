from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Float, Boolean
from sqlalchemy.sql import func
from backend.app.models.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(String(50), nullable=False)  # ai_query, recommendation, data_access, pii_check, guardrail, approval
    actor = Column(String(100), nullable=False)  # user, agent:budget, system, n8n
    action = Column(String(200), nullable=False)
    resource = Column(String(200))  # what was accessed/modified
    detail = Column(Text)
    risk_level = Column(String(20), default="low")  # low, medium, high, critical
    pii_detected = Column(Boolean, default=False)
    pii_fields = Column(JSON, default=[])
    guardrail_triggered = Column(Boolean, default=False)
    guardrail_rule = Column(String(200))
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    model_used = Column(String(100))
    cost_usd = Column(Float, default=0)
    ip_address = Column(String(50))
    session_id = Column(String(50))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
