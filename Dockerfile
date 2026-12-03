# Targets: the default (last stage) is the API alone; --target monolithic adds the frontend bundle,
# which the API serves on its own port with ARCHITECTURE=monolithic

# Frontend bundle that calls the API on the same origin, under /api
FROM node:24-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
RUN VITE_API_BASE_URL=/api npm run build

FROM python:3.12-slim AS api

ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app
RUN pip install --no-cache-dir uv

# Dependencies first so code changes reuse this layer
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY sql ./sql
COPY scripts ./scripts
COPY data ./data

EXPOSE 8000
CMD ["uvicorn", "api.main:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8000"]

# API + frontend on one port, 8000 like the API alone; the worker still runs as its own service
FROM api AS monolithic
ENV ARCHITECTURE=monolithic
COPY --from=web /web/dist ./frontend/dist

# Default target: the API alone (microservice), which skips the frontend build
FROM api
