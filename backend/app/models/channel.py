from sqlalchemy import Column, Integer, String, Numeric, Float, Date
from backend.app.models.base import Base


class ChannelDailySummary(Base):
    __tablename__ = "channel_daily_summary"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False)
    channel = Column(String(50), nullable=False)
    total_spend = Column(Numeric(10, 2), default=0)
    total_revenue = Column(Numeric(10, 2), default=0)
    orders = Column(Integer, default=0)
    new_customers = Column(Integer, default=0)
    returning_customers = Column(Integer, default=0)
    roas = Column(Float, default=0)
    blended_cpa = Column(Numeric(10, 2), default=0)
    aov = Column(Numeric(10, 2), default=0)
