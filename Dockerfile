# PawDividend simulated sandbox — single uvicorn process, SQLite workspaces on local disk.
# Consistent with doc/adr-0002-hosting-and-runtime-architecture.md (Option A).
# Not yet deployed; see doc/hosting-recommendation.md.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PAWDIVIDEND_HOST=0.0.0.0 \
    PAWDIVIDEND_PORT=8000 \
    PAWDIVIDEND_SECURE_COOKIES=1 \
    PAWDIVIDEND_TRUST_FORWARDED_FOR=1

WORKDIR /app

COPY requirements-serving.txt ./
RUN pip install --no-cache-dir -r requirements-serving.txt

# Runtime code only: the application package, shared config helpers, and the launcher.
COPY src/aifurgood ./src/aifurgood
COPY src/pawdividend ./src/pawdividend
COPY scripts/run_pawdividend_app.py ./scripts/run_pawdividend_app.py

RUN useradd --create-home --uid 10001 pawdividend && chown -R pawdividend:pawdividend /app
USER pawdividend

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health').status==200 else 1)"

CMD ["python", "scripts/run_pawdividend_app.py"]
