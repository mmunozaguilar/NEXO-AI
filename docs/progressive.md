# v0.4: local-first progressive routing and acknowledged context

## 1. Escalation

`nexo_progressive.py` extends the verified v0.3 deterministic CPU router. CPU-final results stop escalation. For explicitly requested draft tasks, it plans Swift then Original; unknown or ambiguous tasks go to operator review. The default CLI and MCP tool do not invoke models or cloud services.

```sh
printf '%s\n' '{"type":"request","text":"suma 15 y 10"}' | python3 nexo_progressive.py
printf '%s\n' '{"type":"draft","op":"rewrite","text":"Rewrite this synthetic example."}' | python3 nexo_progressive.py
```

Optional local model endpoints must be explicitly provided as `--backend swift=PORT:MODEL` and/or `--backend original=PORT:MODEL` plus `--confirm-exclusive` only when the operator owns the local GPU/server reservation. The adapter checks that the exact intended model is loaded on each loopback server; it never starts, stops or switches models. The CLI returns provisional drafts, never automatically final. In the Python API `cascade(..., verify=trusted_verifier)` accepts only when a caller-controlled independent verifier returns true; rejection/error can move to Original, then operator review. No automatic paid call exists. An already-running cloud MCP client has already consumed an interaction; use CLI first for genuinely avoidable requests.

## 2. Verified semantic equivalences

Instead of fuzzy similarity memory, normalize a narrow bilingual arithmetic grammar and exact decimal operands to typed tasks, canonicalize commutative addition/multiplication, and reuse the private v0.3 cache. Distinct noncommutative order, changed operands, ambiguous syntax and extra requests are never matched. For example, "suma 7 y 12" and "add 12 and 7" reuse the same verified result. This is not general semantic retrieval or paraphrase understanding; do not use it for medical, legal, programming or ambiguous questions. Source hashes and TTL continue to protect deterministic memory. Cache is opt-in.

## 3. Incremental context

`nexo_delta.py send --root /path/to/corpus file.md` constructs an exact full packet. A trusted receiver `nexo_delta.py apply` reconstructs it and emits snapshot + acknowledgment. Preserve the receiver's actual snapshot and acknowledgment privately. The next sender can use `--ack ack.json` and the receiver `apply --previous snapshot.json`; extract the respective objects from the prior output. Delta contains changed files and deletes, base and target SHA-256 manifests. The receiver recomputes both hashes and rejects corrupted/wrong-base packets; request full on failure. Acknowledgments must come from the actual receiver, not be invented from a partial index. No remote send, storage or client hook is automatic; a stateless chat model cannot reconstruct deltas unless its receiving application maintains the protocol. Never provide partial evidence to a fresh chat as though it had acknowledged an original.

On six public research documents, a synthetic edit of one source gave 22,231-byte full vs 3,164-byte delta (85.77% reduction); unchanged packet 206 bytes (99.07%). Including the 731-byte acknowledgment per round trip: 83.04% and 95.92% reductions. Exact reconstruction. These are compact JSON **bytes**, not tokens or provider quota; no cloud integration tested.

## 4. Per-task budget

Local model attempts default 2, reserved output 1,024 tokens, 512/attempt, combined prompt bytes 24,000, 90 seconds. Override through CLI parameters. Reserve each attempt's output cap before sending; do not spend remaining budget after exhaustion. Report backend-provided prompt/completion counts when available, unknown usage otherwise. Timeout bounds client requests and future attempts, not guaranteed remote kernel cancellation. Never promise a token rate or USD cost based on output limits. Cloud quota/price controls remain external.

## 5. Feedback and safe learning

Explicit operator-verified feedback records can be passed via `--feedback feedback.json`; each record includes stage (swift/original), kind (summarize/translate/rewrite), distinct case_id, verified=true and passed=true/false. The policy can only skip an unreliable candidate stage: at least 20 distinct verified cases of the same kind and ≥30% failure. It never lowers quality gates, auto-promotes an unreliable answer, accepts model self-grading, updates weights or persists raw prompts. Thresholds are conservative operational defaults, not statistically validated. Keep feedback private.

## Validation and current limits

Frozen bank e98f900, first implementation ba1794f: 12/12 equivalent pairs with 12 verified cache hits, 6/6 different queries answered without false cache hits, 10/10 unsupported requests abstained, 5/5 simulated cascade scenarios. Offline no network or GPU. Real Swift/Original cascade, general semantic memory, end-to-end quality and real billing/allowance savings have **not** been measured. GPU reservation belongs to another experiment; no interruption or paid calls. Synthetic edit benchmark is transport only. See [recorded results](../benchmarks/progressive/results.json).

```sh
sha256sum -c benchmarks/progressive/frozen.sha256
python3 benchmarks/progressive/evaluate.py --check
python3 -m unittest discover -s tests -v
```
