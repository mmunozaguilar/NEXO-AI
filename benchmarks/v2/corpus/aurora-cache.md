# aurora-cache — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Expiration
Aurora entries expire after 45 seconds. Stale reads may last another 12 seconds, but not for billing keys.

## Capacity
Shard capacity is 2400 entries; reserve 160 slots for invalidations. Eviction starts at 2240 entries.

## Stampede
A single leader refreshes a missing key under a 350 ms lease. Followers retry once with jitter of 17–31 ms.

## Hashing
Keys are normalized with Unicode NFC before SHA-256. Do not lower-case customer identifiers.

## Failure
After three consecutive upstream errors, Aurora serves an explicitly marked stale value for read-only requests; writes return 503.

## Metrics
The cache-hit numerator excludes negative-cache responses. The denominator includes all eligible read lookups.

## Invalidation
The invalidation sequence is monotonically increasing per tenant; gaps trigger a full resync, not speculative replay.

## Memory
The memory alarm is 720 MiB sustained for 20 seconds; the alarm alone never flushes the cache.

