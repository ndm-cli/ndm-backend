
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
ARG UV_VERSION=0.13.13
ARG UV_INSTALLER_SHA256=6a1d7a83617dc91eaf8a991bc49a9995582d729805fb49eccc4706e9066c0f4d

RUN curl -LsSf -o /tmp/uv-install.sh \
    "https://astral.sh/uv/${UV_VERSION}/install.sh" \
    && echo "${UV_INSTALLER_SHA256}  /tmp/uv-install.sh" | sha256sum -c - \
    && sh /tmp/uv-install.sh \
    && rm -f /tmp/uv-install.sh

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

# Runtime libraries and privilege-dropping utility
RUN apt-get update && apt-get install -y \
    libpq5 \
    gosu \
    && rm -rf /var/lib/apt/lists/*

# Copy application source
COPY --from=builder /app /app

# Runtime environment
ENV PATH="/app/.venv/bin:${PATH}" \
    DJANGO_ENV=production \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Create non-root user and prepare directories
RUN useradd -U -u 1000 appuser \
    && mkdir -p /app/staticfiles /var/log/ndm-seccheck \
    && chown -R appuser:appuser /app /var/log/ndm-seccheck

# Entrypoint
COPY --chmod=755 entrypoint.sh /entrypoint.sh

# Start as root so the entrypoint can initialize volume permissions
USER root

# Healthcheck runs as the application user
HEALTHCHECK \
    --interval=30s \
    --timeout=10s \
    --start-period=60s \
    --retries=3 \
    CMD ["gosu", "appuser", "python", "manage.py", "health"]

EXPOSE 8000

CMD ["/entrypoint.sh"]
