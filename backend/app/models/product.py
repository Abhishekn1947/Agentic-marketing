from sqlalchemy import Column, Integer, String, Numeric, Float, Text
from backend.app.models.base import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    base_price = Column(Numeric(10, 2), nullable=False)
    avg_margin = Column(Float, nullable=False)
    bestseller_rank = Column(Integer)
    seasonal_peak = Column(String(100))
    description = Column(Text)
