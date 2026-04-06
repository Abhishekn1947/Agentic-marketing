from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.sql import func
from backend.app.models.base import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(50), nullable=False, index=True)
    role = Column(String(10), nullable=False)  # 'user' or 'agent'
    content = Column(Text, nullable=False)
    agent_used = Column(String(50))
    tools_called = Column(JSON, default=[])
    created_at = Column(DateTime(timezone=True), server_default=func.now())
