# granite-db — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Isolation
Granite uses serializable transactions for inventory reservations; read-only dashboards use snapshot isolation.

## Index
The orders lookup uses a composite index on (tenant_id, created_at, id); tenant_id must be the leading column.

## Migration
Backfill runs in batches of 1800 rows and sleeps 250 ms between batches; pause above 65% replication lag budget.

## Backup
A full backup is weekly, incremental every 4 hours. Restore objective is 90 minutes.

## Retries
Retry serialization failures at most twice with random delays of 20–80 ms, using a fresh transaction.

## Consistency
Inventory quantity cannot go below zero; the invariant is enforced inside the same transaction as reservation.

## Replica
Read replicas may serve reports only; reservation decisions always use the primary.

## Nulls
A missing tax code is NULL, not an empty string; migration must distinguish both existing forms.

