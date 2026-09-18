# ---- Base Image ----
FROM python:3.13-slim AS base

# System deps
RUN apt-get update && apt-get install -y \
    curl build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# ---- Install uv ----
RUN curl -LsSf https://astral.sh/uv/install.sh | sh

ENV PATH="/root/.local/bin:${PATH}"

# ---- Workdir ----
WORKDIR /app

# ---- Copy project ----
COPY pyproject.toml uv.lock ./
COPY . .

# ---- Install dependencies ----
RUN uv sync --frozen

# --- Set dummy environment variables for static files ----
ENV SECRET_KEY="dummy"

# ---- Collect static files ----
RUN uv run python manage.py collectstatic --noinput

# ---- Runtime Environment ----
ENV DJANGO_ENV=production \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# ---- Expose port ----
EXPOSE 8000

# ---- Entrypoint ----
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

CMD ["/entrypoint.sh"]