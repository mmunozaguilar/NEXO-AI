# v0.3: resolve locally, remember safely, count real costs

## Routing

Run before opening or invoking a paid assistant:
```sh
printf '%s\n' '{"type":"request","text":"calcula 18 * 4"}' | python3 nexo_route.py
printf '%s\n' '{"type":"arithmetic","op":"percent_reduction","values":["100","39"]}' | python3 nexo_route.py
printf '%s\n' '{"type":"json_lookup","file":"inventory.json","path":["warehouse","capacity"]}' | python3 nexo_route.py --root benchmarks/router/fixtures --allow-json inventory.json
```

Exact arithmetic uses bounded decimal strings and rational output (e.g., 1/3); count operations define whitespace words, Python splitlines, non-overlapping case-sensitive occurrences. JSON lookup supports only exact scalars and explicit authorized files within the chosen root. Free-form arithmetic grammar is deliberately narrow; no eval, shell, internet, or automatic cloud calls. Draft summarize/translate/rewrite is a candidate, not a finished answer; must be verified by an operator or a suitable model. Unsupported, ambiguous or invalid inputs go to review. The operator can use a local model, instant chat or paid model as appropriate after review; the router never silently selects a paid provider.

The MCP adapter also lists `nexo_route` (launch with optional repeated `--route-json file.json` to approve JSON sources). A cloud assistant calling MCP has already made a cloud interaction, so do not count that invocation as an entirely avoided network request. The pre-cloud CLI is the path that can avoid an entire paid request.

## Exact memory

Opt-in `--cache /path/to/private-cache.sqlite`. Cache only successful deterministic scalar results; never unverified AI responses or review/candidate tasks. Key includes algorithm version, canonical task and source content hash when applicable. Reads never return stale data after a source change; entries expire after a day by default, with a 512-entry cap. Integrity checksum detects accidental corruption, not malicious local tampering. Private regular file permissions are enforced on POSIX; on other OS use the account's private directory and ACL. Result values may themselves be sensitive, even though prompts are not stored verbatim. Never commit cache files. For inexpensive arithmetic cache lookup can be slower than recomputation, as the benchmark shows.

## Real cost accounting

`--batch` emits actual local-final, review, candidate, cache-hit, cloud-call and model-call counts and measured routing latency. A local-final result can represent a genuinely avoidable cloud call **only if that task would otherwise have been sent remotely**; a review is not a success. For fixed-price plans, fewer paid interactions may increase usable allowance, but dollars billed stay unchanged unless actual plan spend changes. Local power use must be measured separately.

To reconcile two *actual* itemized metered-API exports of matched tasks after quality acceptance, use `python3 nexo_route.py --compare-metered < matched.json`. Input is an object with baseline and routed arrays. Each row requires task_sha256 (64 hex unique hash of the matched task), identical config string, billing="metered_api", source="actual_usage_export", accepted=true, billed_usd (decimal string from actual usage export). Optional local_energy_usd is a separately measured and apportioned decimal cost for each row, on both arms; otherwise net cost is unknown. The function refuses unmatched tasks, differing configurations, rejected results and fixed subscriptions. It reconciles user-provided data; it does not authenticate invoices or estimate provider prices. A zero API charge without control does not measure savings.

For a subscription-quota experiment follow the independent A/B protocol in methodology.md: same tasks, model, effort, account usage windows, count all attempts and human corrections, no concurrent sessions, no reset or extra credits, report insufficient resolution. At this check the account API remains unavailable (-32000) and the GPU is reserved for separate training. No controlled quota A/B or live draft-model run has been completed.

See [frozen 63-case result](../benchmarks/router/README.md). The next stage is independent realistic task suites and user-approved actual billing exports, plus live candidate quality.
