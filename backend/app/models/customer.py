from sqlalchemy import Column, Integer, String, Numeric, Float, Date, DateTime
from backend.app.models.base import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), nullable=False, unique=True)
    first_order = Column(Date)
    last_order = Column(Date)
    total_orders = Column(Integer, default=0)
    total_spent = Column(Numeric(10, 2), default=0)
    aov = Column(Numeric(10, 2), default=0)
    ltv = Column(Numeric(10, 2), default=0)
    segment = Column(String(50), nullable=False)
    preferred_channel = Column(String(50))
    geo = Column(String(10))
    device = Column(String(20))


class CustomerEvent(Base):
    __tablename__ = "customer_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, nullable=False)
    session_id = Column(String(50), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    event_type = Column(String(50), nullable=False)
    page = Column(String(255))
    product_id = Column(Integer)
    device = Column(String(20))
    source = Column(String(50))
