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
<!-- TODO: Add the cached option and the analysis results to the response. -->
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
    "implementation": "still in development",
    //... more fields will be added here in the future
  }
}
```