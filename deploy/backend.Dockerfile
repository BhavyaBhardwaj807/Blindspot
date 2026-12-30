FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 blindspot
COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/scripts/__init__.py backend/scripts/demo_data.py backend/scripts/production_worker.py ./scripts/
COPY backend/alembic.ini .
COPY deploy/demo-data.json ./demo-data.json
USER blindspot
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--no-proxy-headers"]
