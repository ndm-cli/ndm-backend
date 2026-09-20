# Docker Setup

This guide explains how to pull the Docker image from **GHCR** and start the backend afterward.

## Prerequisites

- Docker Engine or Docker Desktop
- A suitable `.env` file with the required environment variables

At startup, `config/settings.py` expects at least the following variables:

- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST`
- `POSTGRES_PORT`
- `SECRET_KEY`
- `DEBUG`
- `ALLOWED_HOSTS`
- `CSRF_TRUSTED_ORIGINS`

## 1) Pull the image from GHCR

```powershell
docker pull ghcr.io/ndm-cli/ndm-backend:latest
```


## 2) Prepare the `.env` file

Create a `.env` file in the project context or pass it to the container with `--env-file`.

Minimal example:

```env
POSTGRES_DB=ndm
POSTGRES_USER=ndm
POSTGRES_PASSWORD=secret
POSTGRES_HOST=host.docker.internal
POSTGRES_PORT=5432
SECRET_KEY=replace-me
DEBUG=false
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost:8000
```

## 3) Start the backend

When the container starts, it automatically performs these steps:

- `python manage.py migrate`
- `python manage.py collectstatic --noinput`
- Starts Gunicorn on `0.0.0.0:8000`

Start the container like this:

```powershell
docker run --rm `
  --name ndm-backend `
  --env-file .env `
  -p 8000:8000 `
  ghcr.io/ndm-cli/ndm-backend:latest
```

After that, the backend is available on the following ports:

- API: `http://localhost:8000`
- Admin / Django frontend: `http://localhost:8000/admin`

## 4) Important project notes

- The image is based on Python 3.13 and uses `uv` for dependency installation.
- The build already requires system packages for PostgreSQL and the Python dependencies.
- **Important:** The dependencies are expected to grow further in the future because the sandbox implementation will continue to be expanded. Plan for additional Python and possibly system dependencies in later releases.

## 5) If you want to build the image yourself

If you prefer building locally instead of using GHCR, you can use the Dockerfile from this repository:

```powershell
docker build -t ndm-backend:local .
```

Then start it in the same way:

```powershell
docker run --rm `
  --name ndm-backend `
  --env-file .env `
  -p 8000:8000 `
  ndm-backend:local
```
