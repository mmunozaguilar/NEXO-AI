# delta-retention — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Hot
Delta retains hot events for 14 days and cold encrypted snapshots for 180 days.

## Delete
Deletion requests are applied within 9 business days; legal hold suspends only the affected record.

## Encryption
Each archive uses a per-batch data encryption key wrapped by a separately managed key encryption key.

## Restore
A restore uses a quarantined namespace; integrity is checked against a manifest before promotion.

## Compaction
Compaction may merge immutable partitions, but must preserve tombstones until all replicas checkpoint.

## Audit
Audit entries keep record ID, action and policy version; payload content is never included.

## Test
Quarterly restoration samples 37 randomly chosen objects across all storage tiers.

## Alert
A missing snapshot for two daily intervals raises a critical alert; no retention extension is automatic.

