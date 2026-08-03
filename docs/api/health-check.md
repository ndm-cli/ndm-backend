# Health Check

## Endpoint

GET `/api/v1/health/`

## Description

Checks whether the backend is running and able to process requests.

## Response

Status: 200 OK

```json
{
  "status": "ok",
  "service": "ndm-backend"
}
```