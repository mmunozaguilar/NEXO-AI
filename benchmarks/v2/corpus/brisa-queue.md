# brisa-queue — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Delivery
Brisa uses at-least-once delivery, with deduplication by event_id for 18 hours.

## Backoff
Retry delays are 2, 7, 19 and 43 seconds; fifth failure enters the dead-letter queue.

## Ack
Acknowledge only after the database transaction commits. A timeout is not proof of failure.

## Lease
Visibility lease is 75 seconds and renews every 25 seconds while a worker is active.

## Ordering
Messages preserve per-account order only, never global chronological order.

## Backpressure
Pause intake above 900 unacknowledged jobs; resume below 630.

## Poison
The dead-letter envelope retains schema_version, event_id and failure_class, but strips the raw customer payload.

## Shutdown
Drain running jobs for 18 seconds. Return unacknowledged jobs to the queue instead of marking success.

