from sqlalchemy import Column, Integer, String, Numeric, Date, Boolean
from backend.app.models.base import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, nullable=False)
    date = Column(Date, nullable=False)
    product_id = Column(Integer, nullable=False)
    product_name = Column(String(255))
    quantity = Column(Integer, default=1)
    unit_price = Column(Numeric(10, 2), nullable=False)
    total = Column(Numeric(10, 2), nullable=False)
    coupon_code = Column(String(50))
    source = Column(String(50))
    device = Column(String(20))
    shipping_address_differs = Column(Boolean, default=False)
