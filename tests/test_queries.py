import pytest
from sqlalchemy import create_engine, text
from src.database.queries import (
    get_kpi_metrics, get_monthly_revenue, get_top_products,
    get_customer_segments, get_daily_orders_trend, get_category_breakdown,
)
from src.data.seed_database import seed

@pytest.fixture
def engine():
    eng = create_engine("sqlite:///:memory:")
    with eng.begin() as con:
        con.execute(text("CREATE TABLE customers(id INTEGER, segment TEXT)"))
        con.execute(text("CREATE TABLE products(id INTEGER, name TEXT, category TEXT)"))
        con.execute(text("CREATE TABLE orders(id INTEGER, total_amount REAL, customer_id INTEGER, status TEXT, order_date DATE, product_id INTEGER)"))
        con.execute(text("INSERT INTO customers VALUES(1,'Premium'),(2,'Basic')"))
        con.execute(text("INSERT INTO products VALUES(1,'Keyboard','Electronics'),(2,'Book','Books')"))
        con.execute(text("INSERT INTO orders VALUES(1,100,1,'Completed','2025-01-01',1),(2,200,2,'Completed','2025-01-15',2),(3,50,1,'Pending','2025-01-20',1)"))
    yield eng
    eng.dispose()

def test_kpi_metrics(engine):
    assert get_kpi_metrics(engine) == {"total_revenue":300.0,"total_orders":2,"total_customers":2,"avg_order_value":150.0}
    assert get_kpi_metrics(engine,category="Books")["total_revenue"] == 200
    assert get_kpi_metrics(engine,start="2025-01-15",end="2025-01-15")["total_orders"] == 1
    assert get_kpi_metrics(engine,category="not-a-category") == {"total_revenue":0.0,"total_orders":0,"total_customers":0,"avg_order_value":0.0}

def test_charts_reconcile(engine):
    assert get_monthly_revenue(engine).iloc[0]["revenue"] == 300
    assert get_category_breakdown(engine).revenue.sum() == 300
    assert get_customer_segments(engine)["count"].sum() == 2
    assert get_top_products(engine,n=1).iloc[0]["product"] == "Book"
    assert get_daily_orders_trend(engine,start="2025-01-01",end="2025-01-31").orders.sum() == 2

def test_validation_and_parameter_binding(engine):
    assert get_kpi_metrics(engine,category="' OR 1=1 --")["total_orders"] == 0
    with pytest.raises(ValueError):
        get_top_products(engine,n="1; DROP TABLE orders")
    with pytest.raises(ValueError):
        get_kpi_metrics(engine,start="2025-02-01",end="2025-01-01")

def test_seed_idempotent_and_deterministic():
    a,b = create_engine("sqlite:///:memory:"),create_engine("sqlite:///:memory:")
    assert seed(a) and seed(b)
    assert seed(a) is False
    assert get_kpi_metrics(a) == get_kpi_metrics(b)
    assert 0 < get_kpi_metrics(a)["total_orders"] < 4000
    a.dispose();b.dispose()
