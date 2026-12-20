#!/bin/sh
set -e

# Initialize volume permissions and drop privileges
if [ "$(id -u)" = "0" ]; then
    echo "Initializing volume permissions..."

    mkdir -p /app/staticfiles /var/log/ndm-seccheck

    chown -R appuser:appuser \
        /app/staticfiles \
        /var/log/ndm-seccheck

    echo "Switching to appuser..."

    exec gosu appuser "$0" "$@"
fi

echo "Running migrations..."
python manage.py migrate --noinput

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
    --access-logfile -