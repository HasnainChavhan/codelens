"""Read-only, parameterized analytics queries. Date filters are inclusive."""
from datetime import date
import pandas as pd
from sqlalchemy import text


def _filters(start=None, end=None, category=None, alias="o"):
    params = {}
    clauses = [f"{alias}.status = 'Completed'"]
    if start:
        params["start"] = date.fromisoformat(str(start)).isoformat()
        clauses.append(f"{alias}.order_date >= :start")
    if end:
        params["end"] = date.fromisoformat(str(end)).isoformat()
        clauses.append(f"{alias}.order_date <= :end")
    if start and end and params["start"] > params["end"]:
        raise ValueError("Start date must be before end date")
    if category:
        params["category"] = str(category)
        clauses.append(f"{alias}.product_id IN (SELECT id FROM products WHERE category = :category)")
    return " AND ".join(clauses), params


def _select(engine, sql, params):
    with engine.connect() as con:
        return pd.read_sql(text(sql), con, params=params)


def get_kpi_metrics(engine, start=None, end=None, category=None):
    where, params = _filters(start, end, category)
    row = _select(engine, f"""
        SELECT COALESCE(SUM(o.total_amount),0) AS total_revenue,
               COUNT(o.id) AS total_orders, COUNT(DISTINCT o.customer_id) AS total_customers
        FROM orders o WHERE {where}
    """, params).iloc[0]
    revenue, orders, customers = float(row.total_revenue), int(row.total_orders), int(row.total_customers)
    return {"total_revenue": revenue, "total_orders": orders,
            "avg_order_value": revenue / orders if orders else 0.0,
            "total_customers": customers}


def get_monthly_revenue(engine, start=None, end=None, category=None):
    where, params = _filters(start, end, category)
    month = "strftime('%Y-%m', o.order_date)" if engine.name == "sqlite" else "to_char(o.order_date, 'YYYY-MM')"
    return _select(engine, f"SELECT {month} AS month, SUM(o.total_amount) AS revenue FROM orders o WHERE {where} GROUP BY month ORDER BY month", params)


def get_top_products(engine, n=10, start=None, end=None, category=None):
    if not isinstance(n, int) or not 1 <= n <= 100:
        raise ValueError("n must be an integer between 1 and 100")
    where, params = _filters(start, end, category)
    params["n"] = n
    return _select(engine, f"""
        SELECT p.name AS product, SUM(o.total_amount) AS revenue, COUNT(o.id) AS orders
        FROM orders o JOIN products p ON o.product_id = p.id
        WHERE {where} GROUP BY p.id, p.name ORDER BY revenue DESC, p.name LIMIT :n
    """, params)


def get_customer_segments(engine, start=None, end=None, category=None):
    where, params = _filters(start, end, category)
    return _select(engine, f"""
        SELECT c.segment, COUNT(DISTINCT c.id) AS count, SUM(o.total_amount) AS revenue
        FROM orders o JOIN customers c ON c.id = o.customer_id
        WHERE {where} GROUP BY c.segment ORDER BY c.segment
    """, params)


def get_category_breakdown(engine, start=None, end=None, category=None):
    where, params = _filters(start, end, category)
    return _select(engine, f"""
        SELECT p.category, SUM(o.total_amount) AS revenue FROM orders o JOIN products p ON p.id = o.product_id
        WHERE {where} GROUP BY p.category ORDER BY revenue DESC, p.category
    """, params)


def get_daily_orders_trend(engine, days=30, start=None, end=None, category=None):
    from datetime import timedelta
    if not isinstance(days, int) or not 1 <= days <= 3660:
        raise ValueError("days must be an integer between 1 and 3660")
    if not start and not end:
        end = date.today().isoformat()
        start = (date.today() - timedelta(days=days-1)).isoformat()
    where, params = _filters(start, end, category)
    return _select(engine, f"SELECT o.order_date AS date, COUNT(o.id) AS orders FROM orders o WHERE {where} GROUP BY o.order_date ORDER BY o.order_date", params)
