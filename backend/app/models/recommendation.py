from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Float
from sqlalchemy.sql import func
from backend.app.models.base import Base


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent = Column(String(50), nullable=False)
    title = Column(String(500), nullable=False)
    reasoning = Column(Text, nullable=False)
    action = Column(Text, nullable=False)
    expected_outcome = Column(Text, nullable=False)
    impact_value = Column(String(100))
    impact_level = Column(String(20), default="medium")  # critical, high, medium, low
    data_points = Column(JSON, default={})  # raw numbers backing the recommendation
    status = Column(String(20), default="pending")  # pending, approved, rejected
    approval_note = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
