# Router benchmark v0.3 — frozen synthetic contract

Frozen bank 74cd1f1, implementation 6c25628. 63 new authored cases: 40 deterministic arithmetic/text/JSON tasks, 20 review cases (ambiguous, unsupported or invalid), 3 explicitly labeled draft candidates. No independent author; tests are a routing contract, not general natural-language model quality.

| Run | Correct routing + exact final values | Local final | Review | Draft candidates | Cache hits |
|---|---:|---:|---:|---:|---:|
| No cache | 63/63 | 40 | 20 | 3 | 0 |
| Cold cache | 63/63 | 40 | 20 | 3 | 0 |
| Warm cache | 63/63 | 40 | 20 | 3 | 40 |

No false final responses; no model or cloud calls. The evaluation forbids network sockets. First run wall time 2.326 ms, cold 5.673 ms, warm 2.845 ms; tiny synthetic tasks and one run, not evidence of a general memory speedup. Warm cache avoided recomputing 40 deterministic functions but was slower than the no-cache path in this run.

40/63 (63.49%) locally resolved; 40 potential remote requests avoided in a hypothetical all-cloud baseline. The other 23 are **not completed**; drafts are only suggested for local-model review. The actual router generated zero paid API calls, zero charged API dollars from those calls. No paid comparison was deliberately run. The subscription, electricity and development cost are not zero merely because the router has no network. No verified invoice saving. See results.json.

```sh
sha256sum -c benchmarks/router/frozen.sha256
python3 benchmarks/router/evaluate.py --check
python3 -m unittest discover -s tests -v
```

Non-check mode writes a new results file. The historical v2 evidence benchmark remains separate and continues to run in CI.
