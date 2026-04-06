from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import Customer, CustomerEvent, Order


async def get_segments(db: AsyncSession) -> list[dict]:
    """Return customer segment breakdown with count, avg LTV, avg orders, and avg AOV."""
    stmt = (
        select(
            Customer.segment,
            func.count(Customer.id).label("count"),
            func.avg(Customer.ltv).label("avg_ltv"),
            func.avg(Customer.total_orders).label("avg_orders"),
            func.avg(Customer.aov).label("avg_aov"),
        )
        .group_by(Customer.segment)
        .order_by(func.count(Customer.id).desc())
    )

    rows = (await db.execute(stmt)).all()

    return [
        {
            "segment": row.segment,
            "count": row.count,
            "avg_ltv": round(float(row.avg_ltv or 0), 2),
            "avg_orders": round(float(row.avg_orders or 0), 2),
            "avg_aov": round(float(row.avg_aov or 0), 2),
        }
        for row in rows
    ]


async def get_customer_detail(db: AsyncSession, customer_id: int) -> dict | None:
    """Return a customer record with their orders and last 20 events."""
    # Fetch customer
    stmt = select(Customer).where(Customer.id == customer_id)
    customer = (await db.execute(stmt)).scalar_one_or_none()
    if customer is None:
        return None

    # Fetch orders
    orders_stmt = (
        select(Order)
        .where(Order.customer_id == customer_id)
        .order_by(desc(Order.date))
    )
    orders = (await db.execute(orders_stmt)).scalars().all()

    # Fetch last 20 events
    events_stmt = (
        select(CustomerEvent)
        .where(CustomerEvent.customer_id == customer_id)
        .order_by(desc(CustomerEvent.timestamp))
        .limit(20)
    )
    events = (await db.execute(events_stmt)).scalars().all()

    return {
        "id": customer.id,
        "email": customer.email,
        "first_order": customer.first_order.isoformat() if customer.first_order else None,
        "last_order": customer.last_order.isoformat() if customer.last_order else None,
        "total_orders": customer.total_orders,
        "total_spent": float(customer.total_spent or 0),
        "aov": float(customer.aov or 0),
        "ltv": float(customer.ltv or 0),
        "segment": customer.segment,
        "preferred_channel": customer.preferred_channel,
        "geo": customer.geo,
        "device": customer.device,
        "orders": [
            {
                "id": o.id,
                "date": o.date.isoformat(),
                "product_id": o.product_id,
                "product_name": o.product_name,
                "quantity": o.quantity,
                "unit_price": float(o.unit_price),
                "total": float(o.total),
                "coupon_code": o.coupon_code,
                "source": o.source,
                "device": o.device,
            }
            for o in orders
        ],
        "recent_events": [
            {
                "id": e.id,
                "session_id": e.session_id,
                "timestamp": e.timestamp.isoformat(),
                "event_type": e.event_type,
                "page": e.page,
                "product_id": e.product_id,
                "device": e.device,
                "source": e.source,
            }
            for e in events
        ],
    }
