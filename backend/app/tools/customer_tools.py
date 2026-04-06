from langchain_core.tools import tool
import psycopg2

DB_URL = "postgresql://abhis_m3@localhost:5432/marketing_intelligence"


def _query(sql, params=None):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    conn.close()
    return cols, rows


@tool
def get_customer_profile(customer_id: int) -> str:
    """Get detailed customer profile including purchase history, segment, preferred channel, and order details."""
    cols, rows = _query(
        """
        SELECT id, email, first_order, last_order, total_orders, total_spent::float,
               aov::float, ltv::float, segment, preferred_channel, geo, device
        FROM customers
        WHERE id = %s
        """,
        (customer_id,),
    )
    if not rows:
        return f"Customer {customer_id} not found."

    r = rows[0]
    result = (
        f"Customer Profile (ID {r[0]}):\n"
        f"  Email: {r[1]}\n"
        f"  Segment: {r[8]}\n"
        f"  Preferred Channel: {r[9]}\n"
        f"  Geo: {r[10]} | Device: {r[11]}\n"
        f"  First Order: {r[2]} | Last Order: {r[3]}\n"
        f"  Total Orders: {r[4]} | Total Spent: ${r[5]:,.2f}\n"
        f"  AOV: ${r[6]:,.2f} | LTV: ${r[7]:,.2f}\n"
    )

    # Fetch recent orders
    _, orders = _query(
        """
        SELECT id, date, product_name, quantity, unit_price::float, total::float,
               coupon_code, source, device
        FROM orders
        WHERE customer_id = %s
        ORDER BY date DESC
        LIMIT 10
        """,
        (customer_id,),
    )
    if orders:
        result += "\nRecent Orders:\n"
        result += "Order ID | Date | Product | Qty | Unit Price | Total | Coupon | Source | Device\n"
        for o in orders:
            coupon = o[6] or "none"
            result += (
                f"{o[0]} | {o[1]} | {o[2]} | {o[3]} | ${o[4]:.2f} | "
                f"${o[5]:.2f} | {coupon} | {o[7]} | {o[8]}\n"
            )
    else:
        result += "\nNo orders found for this customer."

    return result


@tool
def search_customers_by_segment(segment: str, limit: int = 10) -> str:
    """Search customers by segment (new_single, gift_buyer, loyal_repeater, holiday_one_time, lapsed). Returns top customers by LTV."""
    valid_segments = ["new_single", "gift_buyer", "loyal_repeater", "holiday_one_time", "lapsed"]
    if segment not in valid_segments:
        return f"Invalid segment '{segment}'. Valid segments: {', '.join(valid_segments)}"

    cols, rows = _query(
        """
        SELECT id, email, total_orders, total_spent::float, aov::float, ltv::float,
               preferred_channel, geo, device, first_order, last_order
        FROM customers
        WHERE segment = %s
        ORDER BY ltv DESC
        LIMIT %s
        """,
        (segment, limit),
    )
    if not rows:
        return f"No customers found in segment '{segment}'."

    result = f"Customers in segment '{segment}' (top {limit} by LTV):\n"
    result += "ID | Email | Orders | Spent | AOV | LTV | Channel | Geo | Device | First | Last\n"
    for r in rows:
        result += (
            f"{r[0]} | {r[1]} | {r[2]} | ${r[3]:,.2f} | ${r[4]:,.2f} | "
            f"${r[5]:,.2f} | {r[6]} | {r[7]} | {r[8]} | {r[9]} | {r[10]}\n"
        )
    return result


@tool
def get_customer_purchase_history(customer_id: int) -> str:
    """Get all orders for a specific customer with product details."""
    cols, rows = _query(
        """
        SELECT o.id, o.date, o.product_id, o.product_name, o.quantity,
               o.unit_price::float, o.total::float, o.coupon_code,
               o.source, o.device, o.shipping_address_differs
        FROM orders o
        WHERE o.customer_id = %s
        ORDER BY o.date DESC
        """,
        (customer_id,),
    )
    if not rows:
        return f"No purchase history found for customer {customer_id}."

    total_spent = sum(r[6] for r in rows)
    total_items = sum(r[4] for r in rows)

    result = (
        f"Purchase History for Customer {customer_id}:\n"
        f"  Total Orders: {len(rows)} | Total Items: {total_items} | "
        f"Total Spent: ${total_spent:,.2f}\n\n"
        "Order ID | Date | Product (ID) | Qty | Unit Price | Total | "
        "Coupon | Source | Device | Gift?\n"
    )
    for r in rows:
        coupon = r[7] or "none"
        gift = "Yes" if r[10] else "No"
        result += (
            f"{r[0]} | {r[1]} | {r[3]} ({r[2]}) | {r[4]} | ${r[5]:.2f} | "
            f"${r[6]:.2f} | {coupon} | {r[8]} | {r[9]} | {gift}\n"
        )
    return result


@tool
def search_products(query: str = "", category: str = "", limit: int = 10) -> str:
    """Search products by name keyword or category. Use this to find gift recommendations.
    Categories include personalized gifts, home decor, accessories, etc."""
    conditions = []
    params = []

    if query:
        conditions.append("LOWER(name) LIKE %s")
        params.append(f"%{query.lower()}%")
    if category:
        conditions.append("LOWER(category) LIKE %s")
        params.append(f"%{category.lower()}%")

    where_clause = " AND ".join(conditions) if conditions else "TRUE"

    cols, rows = _query(
        f"""
        SELECT id, name, category, base_price::float, avg_margin,
               bestseller_rank, seasonal_peak, description
        FROM products
        WHERE {where_clause}
        ORDER BY bestseller_rank ASC NULLS LAST
        LIMIT %s
        """,
        (*params, limit),
    )
    if not rows:
        return f"No products found matching query='{query}' category='{category}'."

    result = f"Products found ({len(rows)} results):\n"
    result += "ID | Name | Category | Price | Margin | Rank | Seasonal Peak\n"
    for r in rows:
        peak = r[6] or "year-round"
        result += (
            f"{r[0]} | {r[1]} | {r[2]} | ${r[3]:.2f} | {r[4]:.0%} | "
            f"#{r[5] or 'N/A'} | {peak}\n"
        )
        if r[7]:
            result += f"  Description: {r[7][:120]}\n"
    return result
