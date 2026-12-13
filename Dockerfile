FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd --create-home --shell /bin/bash ayat && chown -R ayat:ayat /app
USER ayat

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/health')"

CMD ["python", "-c", "from core.migrations import run_migrations; run_migrations(); from dashboard.server import DashboardServer; import uvicorn; uvicorn.run(DashboardServer()._build_app(), host='0.0.0.0', port=8765)"]
