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
def search_products(query: str, n_results: int = 5) -> str:
    """Search product catalog using semantic search. Use for product recommendations and finding products by description."""
    import chromadb
    from backend.app.config import settings

    client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
    try:
        collection = client.get_collection("products")
    except Exception:
        return "Product search index not available. Please ensure ChromaDB is initialized."

    results = collection.query(query_texts=[query], n_results=n_results)

    if not results["ids"] or not results["ids"][0]:
        return f"No products found matching '{query}'."

    ids = results["ids"][0]
    documents = results["documents"][0] if results.get("documents") else [None] * len(ids)
    metadatas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(ids)
    distances = results["distances"][0] if results.get("distances") else [None] * len(ids)

    result = f"Product Search Results for '{query}':\n\n"

    for i, (doc_id, doc, meta, dist) in enumerate(zip(ids, documents, metadatas, distances), 1):
        name = meta.get("name", "Unknown")
        category = meta.get("category", "Unknown")
        price = meta.get("base_price", "N/A")
        margin = meta.get("avg_margin", "N/A")
        rank = meta.get("bestseller_rank", "N/A")
        seasonal = meta.get("seasonal_peak", "N/A")

        result += (
            f"{i}. {name} (ID: {doc_id})\n"
            f"   Category: {category} | Price: ${float(price):,.2f} | "
            f"Margin: {float(margin) * 100:.0f}%\n"
            f"   Bestseller Rank: {rank} | Seasonal Peak: {seasonal}\n"
        )
        if doc:
            result += f"   Description: {doc[:150]}\n"
        if dist is not None:
            relevance = max(0, (1 - dist) * 100)
            result += f"   Relevance: {relevance:.0f}%\n"
        result += "\n"

    return result


@tool
def get_product_performance(product_id: int, days: int = 30) -> str:
    """Get sales performance data for a specific product over the last N days."""
    # Product details
    _, product = _query(
        """
        SELECT id, name, category, base_price::float, avg_margin,
               bestseller_rank, seasonal_peak, description
        FROM products
        WHERE id = %s
        """,
        (product_id,),
    )
    if not product:
        return f"Product {product_id} not found."

    p = product[0]

    # Sales data from orders
    _, sales = _query(
        """
        SELECT COUNT(*) AS order_count,
               SUM(quantity) AS units_sold,
               SUM(total)::float AS total_revenue,
               AVG(total)::float AS avg_order_value,
               COUNT(DISTINCT customer_id) AS unique_customers
        FROM orders
        WHERE product_id = %s AND date >= CURRENT_DATE - %s
        """,
        (product_id, days),
    )

    s = sales[0] if sales else (0, 0, 0, 0, 0)

    # Top sources
    _, sources = _query(
        """
        SELECT source, COUNT(*) AS orders, SUM(total)::float AS revenue
        FROM orders
        WHERE product_id = %s AND date >= CURRENT_DATE - %s
        GROUP BY source
        ORDER BY revenue DESC
        """,
        (product_id, days),
    )

    result = (
        f"Product Performance: {p[1]} (ID {p[0]})\n"
        f"  Category: {p[2]} | Price: ${p[3]:,.2f} | Margin: {p[4] * 100:.0f}%\n"
        f"  Bestseller Rank: {p[5]} | Seasonal Peak: {p[6]}\n\n"
        f"Sales (last {days} days):\n"
        f"  Orders: {s[0] or 0:,} | Units Sold: {s[1] or 0:,}\n"
        f"  Revenue: ${(s[2] or 0):,.2f} | Avg Order Value: ${(s[3] or 0):,.2f}\n"
        f"  Unique Customers: {s[4] or 0:,}\n"
    )

    if sources:
        result += "\nRevenue by Source:\n"
        for src in sources:
            result += f"  {src[0]}: {src[1]} orders, ${src[2]:,.2f} revenue\n"

    return result


@tool
def get_top_products(days: int = 30, limit: int = 10) -> str:
    """Get top-selling products by revenue for the last N days."""
    _, rows = _query(
        """
        SELECT o.product_id, o.product_name,
               p.category, p.base_price::float, p.avg_margin,
               COUNT(*) AS order_count,
               SUM(o.quantity) AS units_sold,
               SUM(o.total)::float AS total_revenue,
               COUNT(DISTINCT o.customer_id) AS unique_customers
        FROM orders o
        LEFT JOIN products p ON o.product_id = p.id
        WHERE o.date >= CURRENT_DATE - %s
        GROUP BY o.product_id, o.product_name, p.category, p.base_price, p.avg_margin
        ORDER BY total_revenue DESC
        LIMIT %s
        """,
        (days, limit),
    )
    if not rows:
        return f"No product sales data found for the last {days} days."

    result = f"Top {limit} Products by Revenue (last {days} days):\n"
    result += "Rank | Product (ID) | Category | Price | Orders | Units | Revenue | Customers\n"

    for i, r in enumerate(rows, 1):
        category = r[2] or "N/A"
        price = r[3] or 0
        result += (
            f"{i} | {r[1]} ({r[0]}) | {category} | ${price:,.2f} | "
            f"{r[5]:,} | {r[6]:,} | ${r[7]:,.2f} | {r[8]:,}\n"
        )

    return result
