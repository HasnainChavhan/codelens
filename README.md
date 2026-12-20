# CodeLens BI — Business Intelligence & Analytics

A SQL-backed sales analytics dashboard built with Plotly Dash, SQLAlchemy and SQLite. Explore completed orders through date range and product-category filters; all charts and KPIs reflect the current query selection.

**Live demonstration:** [CodeLens BI](https://codelens-bi.onrender.com/) (fictional dataset, free hosting; possible cold start).

[CI and container smoke test](https://github.com/HasnainChavhan/codelens-bi/actions/runs/50528827825)

## Run

```bash
python -m venv .venv
# Activate .venv for your operating system
pip install -r requirements.txt
python -m src.dashboard.app
```

Open http://127.0.0.1:8050. The app creates a new fictional SQLite dataset if needed; it never drops existing tables. Set `CODELENS_DB_PATH` to a new path if you already have a local database.

```bash
docker compose up --build
python -m pytest -q tests
```

## Architecture

```mermaid
flowchart LR
  A[Date and category filters] --> B[Dash callback]
  B --> C[Parameterized SQLAlchemy queries]
  C --> D[(SQLite fictional dataset)]
  C --> E[Optional PostgreSQL connection]
  C --> F[Aggregated KPIs and charts]
  F --> A
```

The reproducible demo includes 4,000 fictional orders, 500 anonymous customer IDs and 25 product records in the 2025 calendar year. It uses no personal data or external API. Completed-order revenue, order count, average order value, distinct purchasing customers, category revenue, monthly trends and daily counts are calculated by SQL. The database seed does not delete existing tables and refuses to seed PostgreSQL.

## Operational boundaries

- Pinned Python dependencies, a non-root container, Gunicorn, health endpoint, and automated query/dashboard/container smoke tests.
- Date/category predicates and product limits are parameterized; inputs are validated.
- The default hosted configuration is read-only fictional analytics; no real customer data should be uploaded.
- For a private PostgreSQL deployment, provision the schema and select-only credentials independently. The optional PostgreSQL path is not integration-tested by this CI; require authentication, access controls and backup/monitoring before use with business data.
- The repository retains its separate source-documentation prototype in `app/`; this is not the deployed dashboard.

[Portfolio](https://hasnainchavhan.github.io/) · [Verification map](https://github.com/HasnainChavhan/HasnainChavhan.github.io/blob/main/docs/DEPLOYMENT_STATUS.md)
