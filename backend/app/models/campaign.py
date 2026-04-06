from sqlalchemy import Column, Integer, String, Numeric, Float, Date, ForeignKey
from backend.app.models.base import Base


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True)
    platform = Column(String(50), nullable=False)
    campaign_name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False, default="active")
    daily_budget = Column(Numeric(10, 2), nullable=False, default=0)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date)
    target_audience = Column(String(255))


class DailyCampaignMetric(Base):
    __tablename__ = "daily_campaign_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    ctr = Column(Float, default=0)
    cpc = Column(Numeric(10, 2), default=0)
    spend = Column(Numeric(10, 2), default=0)
    conversions = Column(Integer, default=0)
    revenue = Column(Numeric(10, 2), default=0)
    roas = Column(Float, default=0)
    cpa = Column(Numeric(10, 2), default=0)
    aov = Column(Numeric(10, 2), default=0)
    cart_adds = Column(Integer, default=0)
    checkout_starts = Column(Integer, default=0)


class AdCreative(Base):
    __tablename__ = "ad_creatives"

    id = Column(Integer, primary_key=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    creative_name = Column(String(255), nullable=False)
    format = Column(String(50), nullable=False)
    headline = Column(String(500))
    image_url = Column(String(500))
    status = Column(String(20), nullable=False, default="active")
    created_date = Column(Date, nullable=False)
