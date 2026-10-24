# Sandbox Concurrency and Analysis Queue

## 1. Goal

The NDM backend runs package analyses in isolated OpenSandbox environments. As concurrent analyses increase, the server needs a predictable limit on resource usage and a clear way to handle requests when all available analysis slots are occupied.

This work introduces a global concurrency limit and a bounded FIFO queue. It is an incremental implementation plan: start with capacity control, then add queueing, frontend status updates, and request deduplication.

> This is primarily **concurrency control and job queueing**, not traditional rate limiting. A separate per-user or per-IP rate limit can be added later if needed to protect against request abuse.

## 2. Planned Architecture

### Stage 1 — Measure and Limit Concurrent Sandboxes

1. Run controlled tests with approximately 2, 5, and 10 concurrent analyses.
2. Observe server and analysis behaviour, including:
   - CPU utilization and sustained load
   - RAM usage and whether swap is used
   - Analysis duration and queueing effects
   - Sandbox startup failures, timeouts, and other errors
3. Choose a conservative maximum number of concurrently running analyses based on the observed capacity.
4. Enforce this limit globally across backend processes and workers.
5. Until the queue is implemented, reject requests that cannot be started because the concurrency limit has been reached.

The limit must not be implemented only as a process-local semaphore if multiple backend processes can execute analyses. All workers must share the same capacity accounting.

### Stage 2 — Add a Basic FIFO Job Queue

When all analysis slots are occupied, accept a job into a bounded waiting queue instead of starting another sandbox.

- Use Redis as the shared queue infrastructure.
- Preserve **FIFO (First In, First Out)** ordering: the oldest waiting job is selected first.
- Store useful job metadata, such as a job ID, status, creation timestamp, package/version, and relevant analysis options.
- Keep the timestamp for observability and wait-time estimates; queue order should be established by the queue's ordering mechanism rather than relying on timestamps alone.
- When a running analysis finishes and a slot becomes available, start the next waiting job.
- Set a maximum queue size. If the queue is full, reject new jobs with a clear temporary-capacity response.
- Make job reservation and concurrency-slot accounting atomic across workers so two workers cannot claim the same job or exceed the global limit.

A synchronous Redis client does not, by itself, make a multi-step operation atomic. Use Redis atomic primitives or a suitable transaction/Lua script for operations that must succeed together.

### Stage 3 — Expose Job Status to the Frontend with SSE

Once the queue works reliably without frontend updates, expose job status to clients.

Suggested lifecycle:

`queued` → `running` → `completed` / `failed`

A job may also be rejected before entering the queue if the queue is full. Cancellation can be considered separately if required.

- Return a job ID when a request is accepted for queued or running work.
- Provide a way for the frontend to obtain the current status and queue position.
- Use **Server-Sent Events (SSE)** to push status changes from the backend to the frontend.
- The frontend only needs to receive updates over SSE; it can use ordinary HTTP requests for actions and initial job creation.
- Recalculate queue position from the current queue state instead of storing and updating a position number for every job.
- Provide an estimated time of arrival (ETA) as an estimate, based on observed analysis durations and current workload. Do not treat it as a guarantee.
- Handle disconnected clients and reconnections. Job execution must not depend on an SSE connection staying open.

Polling can remain a simple fallback or debugging mechanism if useful. WebRTC is not required for this server-to-browser status stream.

### Stage 4 — Deduplicate Identical Analysis Requests

Avoid running the same analysis more than once when identical requests arrive while a matching job is queued or running.

- Create a stable deduplication key from all inputs that affect the result, such as package ecosystem/manager, normalized package name, version, and relevant analysis options.
- If a matching job is already queued or running, attach the new request/client to that job rather than enqueueing duplicate work.
- When the job completes, make the same result available to all interested clients.
- Continue using the existing completed-result cache for analyses that have already finished.
- Ensure deduplication is coordinated across backend processes, not only in local memory.

Deduplication is planned after the basic queue and status reporting are working. It is valuable resource optimization, but it should not block the initial capacity-control implementation.

## 3. Redis and Concurrency Guarantees

Redis is the shared coordination layer, but correctness depends on how it is used.

- FIFO queue operations should be atomic.
- Reserving a job and allocating a concurrency slot must be coordinated atomically or through a design that safely recovers from partial failure.
- A process-local `asyncio.Semaphore` alone is insufficient for a global limit across multiple processes.
- A timestamp can help measure waiting time, but it is not by itself a safe concurrency-control mechanism.
- Existing per-package locking and cache behaviour can remain responsible for preventing duplicate analysis work where applicable. The queue and the lock have different purposes: the queue controls capacity and scheduling; the lock coordinates identical work.

The exact Redis data structures and atomic operations will be chosen during implementation, keeping the first version as simple as possible while preserving these guarantees.

## 4. Capacity and Queue Policy

The initial values will be chosen from measurements rather than guessed in advance.

Configuration should cover at least:

- Maximum concurrent analyses
- Maximum number of queued jobs
- Queue/job timeout policy, if needed
- ETA calculation parameters, once status reporting is implemented

If no execution slot is available and the queue is full, return a clear response that indicates temporary capacity exhaustion. Use an HTTP status appropriate to the specific condition and document the response format for the frontend.

## 5. Implementation Sequence

1. **Capacity test and global concurrency limit**
   - Measure server behaviour at increasing levels of concurrency.
   - Choose and enforce a global maximum.
   - Reject overflow requests temporarily.

2. **Redis-backed FIFO queue**
   - Add job representation and queue operations.
   - Enforce queue capacity.
   - Coordinate job claims and global slots safely across workers.
   - Start the next job when capacity becomes available.

3. **Frontend status and SSE**
   - Expose job IDs and status.
   - Push status and queue-position updates.
   - Add a best-effort ETA.

4. **Request deduplication**
   - Reuse queued/running jobs for equivalent requests.
   - Share the completed result with all interested clients.

5. **Integration testing and documentation**
   - Test concurrent requests and the global limit.
   - Verify FIFO ordering and queue-full behaviour.
   - Verify that no job is claimed twice.
   - Test status transitions, SSE disconnect/reconnect, and completed-result cache hits.
   - Test identical requests before and during execution.
   - Document configuration and operational behaviour.

## 6. Scope and Design Principles

- Prefer incremental, testable changes over building a large scheduling system upfront.
- Measure real resource usage before choosing concurrency values.
- Keep the queue bounded to avoid unbounded resource consumption.
- Make the concurrency limit global across all workers.
- Keep job execution independent of frontend connections.
- Treat queue position and ETA as dynamic information, not guarantees.
- Add request deduplication after the basic queue is operational.
- Consider per-user or per-IP rate limiting separately if abuse protection becomes necessary.

## 7. Initial Success Criteria

The first version is successful when:

- The number of running sandbox analyses never exceeds the configured global limit.
- Requests arriving at capacity are either queued or clearly rejected according to the current implementation stage.
- Queued jobs are started in FIFO order.
- A job is not claimed or executed twice due to concurrent workers.
- The frontend can eventually observe job status and queue position through SSE.
- Equivalent queued/running requests can later share a single analysis.
