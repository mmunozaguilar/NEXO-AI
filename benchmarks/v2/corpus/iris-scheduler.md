# iris-scheduler — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Priority
Iris priorities are 0–4, with 4 highest. An aging increment applies after 70 seconds waiting.

## Concurrency
At most 6 CPU tasks and 1 GPU task may run concurrently; jobs declare resource class.

## Deadline
A missed deadline marks the job late, not failed. Cancellation is a separate explicit operation.

## Fairness
Reserve one CPU slot for interactive tasks whenever the background queue exceeds 14 jobs.

## Recovery
Persist the job state before launch. On restart, reconcile running identifiers against live processes.

## Locks
A GPU reservation belongs to its owner, not the client connection. Other owners cannot renew or release it.

## Timeout
Send TERM first, wait 9 seconds, then escalate only to the same verified process group.

## Clock
Relative deadlines use monotonic time; wall clock is recorded for human-readable audit.

