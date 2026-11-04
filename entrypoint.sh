#!/bin/sh
set -e

echo "Running migrations..."
python manage.py migrate

echo "Collecting static files..."
python manage.py collectstatic --noinput

if [ -z "${NDM_API_KEY:-}" ]; then
    printf '\033[1;33mWARNING: NDM backend is running without an API key!\033[0m\n'
    printf 'It is strongly recommended to configure NDM_API_KEY in production.\n\n'
fi

echo "Starting Gunicorn..."
gunicorn config.asgi:application \
    -k uvicorn_worker.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --workers 4 \
    --error-logfile - \
    --access-logfile - \
    --logger-class config.colored_gunicorn.ColoredLogger