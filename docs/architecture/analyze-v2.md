# Analyze a Package

## Workflow
```txt
Client
  │
  ├─ POST /api/v1/analyze
  │
  └─ bekommt:
        job_id
        status=started

Client
  │
  └─ GET /api/v1/analyze/status/<job_id>
        (SSE)

Backend
  │
  ├─ Queue
  ├─ Slot
  ├─ Analyse
  ├─ Speichert Status
  └─ Speichert Result
```
1. The client sends a POST request to the analyze endpoint with the package information.
2. The backend validates the request and enqueues the analysis job and sends back a job_id and status=started.
3. The client opens an SSE connection to `/api/v1/analyze/status/<job_id>`. The backend will respond with the current status of the job, which can be one of the following:
   - `queued`: The job is waiting in the queue to be processed.
   - `direct`: The job is being processed directly without being queued (internal status, you will probably never see this or can just handle this as running).
   - `running`: The job is currently being processed.
   - `waiting_for_completion`: The job is waiting for completion.
   - `complete`: The job has been completed successfully.
   - `failed`: The job has failed due to an error (analysis error, sandbox error, etc.).
   - `failed_to_complete`: The job has failed to complete due to an error (was waiting for completion but did not complete correctly).
   - `timeout`: The job has timed out and will not be completed.
   - `queue_full`: The job has been rejected because the queue is full.
4. if the status is one of the following: `complete`, `failed`, `failed_to_complete`, `timeout`, or `queue_full`, the connection will be closed.
   You will get the final status of the job and the result in the response (another request is not necessary).
5.  (Optional) If the sse is lost or the connection is closed, the client can still get the final status of the job by sending a GET request to `/api/v1/analyze/status/<job_id>`.

## Example

1. Request to analyze a package:

Request:
```http
POST /api/v1/analyze HTTP/1.1
Host: example.com
Content-Type: application/json
{
    "package": "example-package",
    "version": "1.0.0"
}
```

Response:
```http
HTTP/1.1 202 OK
{
    "job_id": "12345",
    "status": "started"
}
```

2. Opening the SSE status stream:

Request:
```http
GET /api/v1/analyze/status/12345 HTTP/1.1
Host: example.com
Content-Type: text/event-stream
```

Response:
```http
event: status
data: {
    "job_id": "12345",
    "status": "queued"
}
```

After some time, the backend will send updates as events:
```http
event: status
data: {
    "job_id": "12345",
    "status": "running"
}
```

Finally, when the job is completed:
```http
event: status
data: {
    "job_id": "12345",
    "status": "complete"
    "result": {
        ...
    }
}
```

## Summary
Endpoints:
- `POST /api/v1/analyze`: Starts the analysis of a package.
- `GET /api/v1/analyze/status/<job_id>`: Polls the status (sse) of the analysis job.
- `GET /api/v1/analyze/result/<job_id>`: Gets the final result of the analysis job (normally not necessary).

## Important
The job_id must be stored by the client.

The job_id is required to:
- open the SSE status stream
- reconnect after a lost SSE connection
- retrieve the final result manually

Without the job_id the analysis result cannot be tracked. 