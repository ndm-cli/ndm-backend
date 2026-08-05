# Analysis

## Endpoint
POST `/api/v1/analyze/`
Body:
```json
{
  "package": str,
  "version": str
}
```
if the version is not provided, the latest version will be used.

## Description
This endpoint is the heart of the NDM backend.  
It runs the package in a sandboxed environment and collects the results of the analysis.

## Response
Status: 200 OK

```json
{
  "package": "requests",
  "version": "2.32.3",

  "cached": false,
  "created_at": "2026-08-05T16:30:14Z",
  "duration_ms": 183,

  "analysis": { // The analysis results (not implemented yet)
    "status": "success",

    "scores": {
      "overall": 18,

      "filesystem": 20,
      "network": 30,
      "processes": 50,
      "secrets": 0
    },

    "summary": {
      "risk": "low",
      "recommendation": "Safe to use"
    },

    "timeline": [],

    "details": {}
  }
}
```