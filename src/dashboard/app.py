"""CodeLens BI: read-only dashboard over a fictional dataset or configured database."""
import os
import logging
from datetime import date
from pathlib import Path

import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
from sqlalchemy import text
from flask import jsonify

from src.database.connection import get_engine
from src.data.seed_database import seed
from src.database.queries import (
    get_kpi_metrics, get_monthly_revenue, get_top_products,
    get_customer_segments, get_category_breakdown, get_daily_orders_trend,
)

logger = logging.getLogger(__name__)
engine = get_engine()
demo_mode = not os.getenv("POSTGRES_HOST")
if demo_mode:
    seed(engine)
with engine.connect() as con:
    earliest, latest = con.execute(text("SELECT MIN(order_date), MAX(order_date) FROM orders")).one()
    categories = con.execute(text("SELECT DISTINCT category FROM products ORDER BY category")).scalars().all()
earliest, latest = str(earliest or date.today()), str(latest or date.today())

app = dash.Dash(__name__, title="CodeLens BI | Sales intelligence",
                assets_folder=str(Path(__file__).with_name("assets")),
                external_stylesheets=[dbc.themes.BOOTSTRAP])
server = app.server

@server.get("/health")
def health():
    try:
        with engine.connect() as con:
            con.execute(text("SELECT 1 FROM orders LIMIT 1"))
        return jsonify(status="ok", database="sqlite" if demo_mode else "postgresql")
    except Exception:
        logger.exception("Database health check failed")
        return jsonify(status="unavailable"), 503

def card(title, value, caption):
    return dbc.Col(html.Div([html.Div(title, className="metric-label"),
                             html.Div(value, className="metric-value"),
                             html.Div(caption, className="small-muted")], className="metric"), xs=12, sm=6, lg=3)

def chart(figure, title):
    figure.update_layout(template="plotly_white", title=dict(text=title, x=0, font=dict(size=17)),
                         font=dict(family="Arial", color="#172638", size=13), margin=dict(l=55,r=20,t=55,b=50),
                         paper_bgcolor="#ffffff", plot_bgcolor="#ffffff", height=325,
                         legend=dict(orientation="h", y=-0.2), hoverlabel=dict(bgcolor="#ffffff"))
    figure.update_xaxes(showgrid=False, automargin=True)
    figure.update_yaxes(gridcolor="#edf1f5", automargin=True)
    return figure

def panel(graph_id):
    return dbc.Col(dcc.Graph(id=graph_id, config={"displayModeBar":False}, className="chart-panel"), xs=12, lg=6)

app.layout = html.Div([
    html.Header([html.Div([html.Div("CodeLens BI", className="brand"), html.Div("Sales intelligence", className="small-muted")]),
                 html.Nav([html.A("Source", href="https://github.com/HasnainChavhan/codelens-bi"), html.A("Portfolio", href="https://hasnainchavhan.github.io/")])], className="topbar"),
    html.Main([
        html.Div([html.H1("Revenue & customer analysis"), html.P("Use a date range and product category to explore completed orders. Every metric is derived from SQL queries."),
                  html.Span("Fictional dataset · 2025" if demo_mode else "Configured database", className="data-label")], className="heading"),
        html.Div([
            html.Div([html.Label("Order date range", htmlFor="dates"), dcc.DatePickerRange(id="dates", start_date=earliest, end_date=latest,
                 min_date_allowed=earliest, max_date_allowed=latest, display_format="MMM D, YYYY", clearable=False)]),
            html.Div([html.Label("Product category", htmlFor="category"), dcc.Dropdown(id="category", options=[{"label":"All categories","value":""}]
                 + [{"label":c,"value":c} for c in categories], value="", clearable=False)], className="category-control"),
            html.Div(id="selection-status", role="status", className="small-muted")
        ], className="filters"),
        dbc.Row(id="kpis", className="g-3 mb-3"),
        dcc.Loading(dbc.Row([panel("monthly"),panel("categories"),panel("products"),panel("segments"),dbc.Col(
            dcc.Graph(id="daily",config={"displayModeBar":False},className="chart-panel"),xs=12)],className="g-3")),
        html.P("Metrics include completed orders only. Customer count is distinct purchasing customers. Fictional data supports demonstration, not business decisions." if demo_mode else "Metrics include completed orders only.",className="small-muted mt-4")
    ], className="main-content")
])

@app.callback(
    [Output("kpis","children"), Output("monthly","figure"), Output("categories","figure"),
     Output("products","figure"), Output("segments","figure"), Output("daily","figure"),
     Output("selection-status","children")],
    [Input("dates","start_date"),Input("dates","end_date"),Input("category","value")]
)
def update_dashboard(start, end, category):
    if not start or not end or not earliest <= start <= end <= latest or category not in ["",*categories]:
        empty = chart(px.scatter(), "Select a valid date range and category")
        return [card("Revenue","—","Completed orders")], empty, empty, empty, empty, empty, "Invalid selection"
    args = {"start":start,"end":end,"category":category or None}
    data = get_kpi_metrics(engine, **args)
    monthly = get_monthly_revenue(engine, **args)
    cats = get_category_breakdown(engine, **args)
    products = get_top_products(engine, **args)
    segments = get_customer_segments(engine, **args)
    daily = get_daily_orders_trend(engine, **args)
    kpis = [card("Revenue", f"${data['total_revenue']:,.2f}", "Completed order value"),
            card("Orders", f"{data['total_orders']:,}", "Completed transactions"),
            card("Average order value", f"${data['avg_order_value']:,.2f}", "Revenue per order"),
            card("Purchasing customers", f"{data['total_customers']:,}", "Distinct customer IDs")]
    return (kpis, chart(px.line(monthly,x="month",y="revenue",markers=True,color_discrete_sequence=["#078c88"]),"Monthly revenue"),
            chart(px.bar(cats,x="category",y="revenue",color_discrete_sequence=["#078c88"]),"Revenue by category"),
            chart(px.bar(products,x="revenue",y="product",orientation="h",color_discrete_sequence=["#24476c"]).update_yaxes(categoryorder="total ascending"),"Top products"),
            chart(px.bar(segments,x="segment",y="count",color_discrete_sequence=["#24476c"]),"Purchasing customers by segment"),
            chart(px.area(daily,x="date",y="orders",color_discrete_sequence=["#078c88"]),"Completed orders by day"),
            f"{category or 'All categories'} · {data['total_orders']:,} matching orders")

if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=int(os.getenv("PORT","8050")))
