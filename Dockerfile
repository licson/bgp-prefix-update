# Stage 1: Build React SPA
FROM node:20-alpine AS web-build
WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci
COPY web/ .
RUN npm run build

# Stage 2: Python build
FROM python:3.12-slim AS python-build
WORKDIR /app
COPY pyproject.toml .
COPY src/ ./src/
RUN pip install --no-cache-dir --default-timeout=120 -e .

# Stage 3: Runtime
FROM python:3.12-slim AS runtime
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpcre2-8-0 && \
    rm -rf /var/lib/apt/lists/*

COPY --from=python-build /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY --from=python-build /usr/local/bin/ /usr/local/bin/
COPY src/ /app/src/
COPY alembic/ /app/alembic/
COPY alembic.ini /app/alembic.ini
COPY --from=web-build /app/web/dist/ /app/web/dist/

EXPOSE 8080

CMD ["python", "-m", "irr_daemon.main"]