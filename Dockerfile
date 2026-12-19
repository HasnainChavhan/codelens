FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8050 CODELENS_DB_PATH=/app/data/ecommerce.db
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home appuser && mkdir -p /app/data && chown appuser:appuser /app/data
COPY src ./src
USER appuser
RUN python -m src.data.seed_database
EXPOSE 8050
CMD ["sh","-c","gunicorn --workers 1 --threads 2 --timeout 60 --bind 0.0.0.0:${PORT:-8050} src.dashboard.app:server"]