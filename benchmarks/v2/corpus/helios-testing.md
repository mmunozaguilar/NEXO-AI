# helios-testing — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Holdout
Helios freezes 60 unseen cases before evaluation; the tuning set is separate and never merged into holdout.

## Scoring
Each task scores one only if every required fact matches the source and the unit is correct.

## Failure
An empty response counts as zero, even when the harness timed out; no missing rows are excluded.

## Latency
Report median and p95 request latency including parsing, retries and validation.

## Repetition
Run five seeds for stochastic inference; keep temperature and model revision fixed.

## Leakage
Test questions and gold answers are hashed before execution; any later edits invalidate blind status.

## Coverage
A comparison has two required sources; a single-source partial match must score zero.

## Budget
Do not buy credits or force usage resets. If consumption is below measurement resolution, report inconclusive.

