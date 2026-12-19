# cobalt-deploy — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Canary
Cobalt starts at 3% traffic for 11 minutes, then advances to 25% only after health gates pass.

## Rollback
Rollback if error rate exceeds baseline by 0.8 percentage points for four consecutive 1-minute windows.

## Schema
Migration is expand then contract. Old readers must support the new nullable column for at least 48 hours.

## Artifact
Artifacts are pinned by SHA-256 digest; a mutable tag is not accepted as provenance.

## Readiness
Readiness probes run every 6 seconds; three failures remove the replica from traffic but do not kill it.

## Freeze
No rollout may begin while a repair is active; emergency patch requires a written bypass decision.

## Logs
Release records contain commit, artifact digest, approver role and UTC timestamp; never credentials.

## Recovery
Recovery is confirmed by 10 healthy minutes plus a synthetic write/read round-trip.

