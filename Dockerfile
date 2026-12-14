# Multi-stage production Dockerfile for Ebai (Python Reflex 0.11) on Render.
# Stage 1 compiles and bundles the static frontend during `docker build`.
# Stage 2 runs ONLY the lightweight Python ASGI server on `$PORT` (single-port).

FROM python:3.12-slim AS builder

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    REFLEX_TELEMETRY_ENABLED=false

# Reflex uses curl + unzip to fetch its pinned Node/Bun frontend toolchain.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    unzip \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY rxconfig.py ./
COPY reflex.lock ./reflex.lock
COPY assets ./assets
COPY ebai ./ebai

# Pre-build the production static frontend so container startup skips Vite/npm.
RUN reflex init && reflex export --frontend-only --no-zip

# ---------------------------------------------------------------------------
# Stage 2: Minimal runtime image (no Node/Bun/node_modules, low RAM footprint)
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    REFLEX_ENV_MODE=prod \
    __REFLEX_SKIP_COMPILE=1 \
    __REFLEX_MOUNT_FRONTEND_COMPILED_APP=1 \
    REFLEX_TELEMETRY_ENABLED=false \
    GRANIAN_WORKERS=1 \
    HOST=0.0.0.0 \
    PORT=10000 \
    EBAI_DB_PATH=/app/data/ebai.db

# Copy installed Python packages & CLI entrypoints from builder.
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy app source, static assets, and pre-built frontend bundle.
COPY rxconfig.py serve_prod.py ./
COPY ebai ./ebai
COPY assets ./assets
COPY --from=builder /app/.web/build/client /app/.web/build/client
COPY --from=builder /app/.web/routes.json /app/.web/routes.json

RUN mkdir -p /app/data /app/uploaded_files

EXPOSE 10000

CMD ["python", "serve_prod.py"]
