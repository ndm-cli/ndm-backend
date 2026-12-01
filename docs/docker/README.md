# Docker Setup

This guide explains how to deploy NDM using Docker Compose. The provided stack includes all required services and is the recommended deployment method.

## Overview

1. Copy .env.example to .env
2. Configure the required variables
3. Run:
```bash
docker compose pull
docker compose up -d
```
## Prerequisites

- Docker Engine or Docker Desktop
- A suitable `.env` file with the required environment variables (see 1)

## 1) Prepare the `.env` file

Create a `.env` file in the project root directory, by copying the `.env.example` file and changing the values as needed.

Use OpenSSL to generate random values for
SECRET_KEY, POSTGRES_PASSWORD, REDIS_PASSWORD,
OPENSANDBOX_SERVER_API_KEY and NDM_API_KEY:
```bash
openssl rand -hex 32
```

## 2) Use the provided `docker-compose.yml` file

Copy the `docker-compose.yml` file from this directory to the project root directory.

In it everything is already configured to run the backend with the required dependencies.

## 3) Start NDM

First you should pull all the images:
```bash
docker compose pull
```

Then start the NDM stack by running the following command in the project root directory:

```bash
docker compose up -d
```

When the container starts, it automatically performs these steps:

- `python manage.py migrate`
- `python manage.py collectstatic --noinput`
- Starts Gunicorn on `0.0.0.0:8000`

After that, the backend is available at:

- API: `http://backend:8000` (Docker DNS)

## 4) Create a Superuser for the Django admin (optional)
This step is only required if you want to access the Django admin interface. The API itself works without creating a superuser.

Run:
```bash
docker exec -it ndm-backend python manage.py createsuperuser
```
Follow the prompts to create your admin account.

## 5) Docker Management

We suggest installing a Docker management tool like [Dockhand](https://dockhand.pro/) to view all the logs and manage the containers. 

This is especially useful for debugging and monitoring the backend.
