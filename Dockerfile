# =============================================================================
# WealthCrucible Production Dockerfile
# =============================================================================
FROM python:3.12-slim AS builder

WORKDIR /app

# Install system dependencies required for compiling C extensions (psycopg, numpy)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN grep -vE '^-e \.' requirements.txt > /tmp/req.txt && pip install --no-cache-dir --user -r /tmp/req.txt


# =============================================================================
# Runtime Stage (Minimal footprint)
# =============================================================================
FROM python:3.12-slim

WORKDIR /app

# Install libpq for PostgreSQL connectivity and curl for container healthchecks
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed python dependencies from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Copy application code, static dashboard, and sample data
COPY pyproject.toml .
COPY src/ ./src/
COPY static/ ./static/
COPY data/ ./data/
COPY mobile/dist-web/ ./mobile/dist-web/
COPY web/out/ ./web/out/

# Expose port (Azure Container Apps defaults to port 8000)
EXPOSE 8000

# Health check probe
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# Start production server
CMD ["uvicorn", "src.api.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
