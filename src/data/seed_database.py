"""Create a deterministic, fictional SQLite dataset. Existing data is never dropped."""
import random
from datetime import date, timedelta
from sqlalchemy import text, inspect
from src.database.connection import get_engine

DATA_START = date(2025, 1, 1)
DATA_END = date(2025, 12, 31)
SEED = 2026
CATEGORIES = {
    "Electronics": ("Desk lamp", "USB hub", "Keyboard", "Headphones", "Webcam"),
    "Home": ("Canvas basket", "Ceramic mug", "Table mat", "Shelf", "Reading light"),
    "Sports": ("Training mat", "Water bottle", "Resistance bands", "Sports bag", "Running belt"),
    "Books": ("Field notes", "Data systems", "Design guide", "Python handbook", "Notebook"),
    "Clothing": ("Cotton shirt", "Hoodie", "Crew socks", "Windbreaker", "Cap"),
}

def seed(engine=None):
    engine = engine or get_engine()
    if engine.name != "sqlite":
        raise RuntimeError("Fictional seed supports SQLite only; provision PostgreSQL separately")
    rng = random.Random(SEED)
    with engine.begin() as conn:
        tables = set(inspect(conn).get_table_names())
        expected = {"orders", "customers", "products"}
        if expected.issubset(tables):
            if conn.execute(text("SELECT COUNT(*) FROM orders")).scalar_one():
                return False
            raise RuntimeError("Existing empty dataset; use a new SQLite path for the demo")
        if tables & expected:
            raise RuntimeError("Partial schema exists; use a new SQLite path")
        conn.execute(text("CREATE TABLE customers (id INTEGER PRIMARY KEY, segment TEXT NOT NULL)"))
        conn.execute(text("CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, price REAL NOT NULL)"))
        conn.execute(text("CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL CHECK(quantity > 0), total_amount REAL NOT NULL CHECK(total_amount >= 0), order_date DATE NOT NULL, status TEXT NOT NULL)"))
        customers = [{"id": i, "segment": rng.choices(["Premium", "Standard", "Basic"], [2,5,3])[0]} for i in range(1,501)]
        products = []
        for category, names in CATEGORIES.items():
            for name in names:
                products.append({"id": len(products)+1, "name": name, "category": category, "price": rng.randint(900,45000)/100})
        orders = []
        for i in range(1,4001):
            product = rng.choice(products)
            quantity = rng.randint(1,4)
            orders.append({"id": i, "customer_id": rng.randint(1,500), "product_id": product["id"], "quantity": quantity,
                           "total_amount": round(product["price"]*quantity, 2), "order_date": (DATA_START+timedelta(days=rng.randrange(365))).isoformat(),
                           "status": rng.choices(["Completed","Pending","Cancelled"], [82,10,8])[0]})
        conn.execute(text("INSERT INTO customers (id, segment) VALUES (:id, :segment)"), customers)
        conn.execute(text("INSERT INTO products (id,name,category,price) VALUES (:id,:name,:category,:price)"), products)
        conn.execute(text("INSERT INTO orders VALUES (:id,:customer_id,:product_id,:quantity,:total_amount,:order_date,:status)"), orders)
        conn.execute(text("CREATE INDEX ix_orders_status_date ON orders(status,order_date)"))
        conn.execute(text("CREATE INDEX ix_orders_product ON orders(product_id)"))
    return True

if __name__ == "__main__":
    seed()
