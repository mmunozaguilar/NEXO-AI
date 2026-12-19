# jade-pipeline — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Input
Jade validates manifest_version 3 and rejects input batches larger than 120 MiB.

## Transform
Normalize decimal fields with exact base-10 arithmetic; binary floating-point rounding is forbidden for totals.

## Output
Write to a temporary file, fsync it, then atomically rename within the same filesystem.

## Idempotency
The result key is source digest plus transform revision; retries never append to an existing result.

## Quarantine
Rows with unknown units are quarantined individually; valid rows continue and the count is reported.

## Checksum
Check SHA-256 against the signed manifest before parsing; any mismatch aborts the whole batch.

## Window
A 15-minute processing window closes at UTC boundaries; late arrivals are stored for the next window.

## Report
Report accepted, quarantined, duplicate and rejected counts, plus the transform revision.

