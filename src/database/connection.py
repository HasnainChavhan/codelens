import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from dotenv import load_dotenv

def get_engine():
    load_dotenv()
    if os.getenv("POSTGRES_HOST"):
        required = ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB")
        missing = [key for key in required if not os.getenv(key)]
        if missing:
            raise RuntimeError("Missing database settings: " + ", ".join(missing))
        url = URL.create("postgresql+psycopg2", username=os.environ["POSTGRES_USER"],
                         password=os.environ["POSTGRES_PASSWORD"], host=os.environ["POSTGRES_HOST"],
                         port=int(os.getenv("POSTGRES_PORT", "5432")), database=os.environ["POSTGRES_DB"])
        return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2)
    path = Path(os.getenv("CODELENS_DB_PATH", "data/ecommerce.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(URL.create("sqlite", database=str(path.resolve())))
