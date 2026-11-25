# syntax=docker/dockerfile:1

# ============================================================
# Builder
# ============================================================
FROM python:3.13-slim AS builder

# Build dependencies
RUN apt-get update && apt-get install -y \
    curl \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN curl -LsSf https://astral.sh/uv/install.sh | sh

ENV PATH="/root/.local/bin:${PATH}"

ENV UV_LINK_MODE=copy

WORKDIR /app

# Copy dependency metadata first
COPY pyproject.toml uv.lock ./

# Install production dependencies into /app/.venv
RUN uv sync --frozen --no-dev --no-editable --no-install-project

# Copy application source
COPY . .

# Install the project itself
RUN uv sync --frozen --no-dev --no-editable


# ============================================================
# Runtime
# ============================================================
FROM python:3.13-slim AS runtime

WORKDIR /app

# Runtime libraries only
RUN apt-get update && apt-get install -y \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy application source
COPY --from=builder /app /app

# Runtime environment
ENV PATH="/app/.venv/bin:${PATH}" \
    DJANGO_ENV=production \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Healthcheck
HEALTHCHECK \
    --interval=30s \
    --timeout=10s \
    --start-period=60s \
    --retries=3 \
    CMD ["python", "manage.py", "health"]

# Entrypoint
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000

CMD ["/entrypoint.sh"]