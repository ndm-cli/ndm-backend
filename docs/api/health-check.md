# Health Check

## Endpoint

GET `/api/v1/health/`

## Description

Checks whether the backend is running and able to process requests.
Checks if the postgres database is reachable.  
Checks if the opensandbox is reachable.
Checks if the redis server is reachable.

## Response

Status: 200 OK

```json
{
  "service": "ndm-backend",
  "backend": "ok",
  "postgres": "healthy",
  "opendsandbox": "healthy",
  "redis": "healthy"
}
```