from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.sql import func
from backend.app.models.base import Base


class AgentActivityLog(Base):
    __tablename__ = "agent_activity_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    type = Column(String(50), nullable=False)
    agent = Column(String(50))
    detail = Column(Text)
    tools = Column(JSON)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
