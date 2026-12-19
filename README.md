# NEXO-AI

Local, extractive context reduction for AI-assisted technical research. NEXO selects relevant source fragments before sending evidence to an assistant; an optional local language model can propose a smaller set of fragment indices. It does not modify model weights.

## Update v0.4: progressive local-first operation

CPU-first, optional local draft candidates (Swift → Original), verified arithmetic-equivalence memory, acknowledged incremental context, explicit per-task budgets and feedback that only escalates away from unreliable stages. Frozen checks: 12/12 equivalent pairs, 6/6 distinct cases without false hits, 10/10 safe abstentions and 5/5 simulated cascades. One edited file reduced the six-document transport packet by 85.77% (83.04% including acknowledgment), with exact reconstruction. No live local-model quality or cloud-billing claims. See [usage and validation](docs/progressive.md).

## Update v0.3: resolve before the cloud

A conservative pre-cloud router, opt-in exact memory and metered-cost reconciler are included. In the frozen 63-case synthetic contract, **40 exact local resolutions, 20 review decisions and 3 draft candidates were routed correctly (63/63)**, without any model or cloud requests. Repeating the bank achieved 40 verified cache hits. This is not a dollar-savings or general model-quality claim.

See [router, memory and real cost accounting](docs/router.md), [benchmark](benchmarks/router/README.md), and `nexo_route.py`. The MCP server also exposes the deterministic router.

## Update v0.2: adaptive retrieval

A new frozen synthetic benchmark (100 questions, 16 source documents) achieved **100/100 evidence checks with 61.08% fewer evidence tokens** (927,500 → 361,006). Ambiguous scope keeps the entire corpus; this happened in 37/100 cases. The historical lexical selector retained 57/100 on this more challenging benchmark. See [results, sparse baselines and limitations](benchmarks/v2/README.md). The earlier 12-case result below remains valid for its own corpus.

The default CPU CLI now uses conservative adaptive source routing. Use `--literal` for the historical lexical selector or `--complete` to force full context. A read-only [MCP stdio adapter](docs/mcp.md) is available; [seven-point research status](docs/roadmap-v2.md) includes pending live QA, dense semantic, quota and external GPU tests.

**Research result (2026-12-19, initial benchmark): 90.72% fewer isolated evidence tokens, with 12/12 required-evidence checks retained in a frozen technical benchmark.** This is not an estimate of billed tokens, overall answer accuracy, or subscription quota savings.

| Retrieval path | Evidence checks | Evidence tokens | Reduction vs. full |
|---|---:|---:|---:|
| Full documents | 12/12 | 82,476 | — |
| CPU lexical selection | 12/12 | 15,238 | 81.52% |
| NEXO + original Qwen | 12/12 | 10,182 | 87.65% |
| NEXO + Swift Qwen | 12/12 | 7,655 | 90.72% |

Measured on AMD RX 9070 XT, Citron, Qwen4-35B-A3B GSQ-RCO IQ2_S and Swift counterpart, DFlash2 Q4_K, confidence 0.5. The CPU path needs no GPU. Different GPUs and models must be validated independently. NEXO is not affiliated with any model vendor.

## Quick start (Python 3.11+)

No Python dependencies for the CPU selector or evidence replay:

```sh
git clone https://github.com/mmunozaguilar/NEXO-AI.git
cd NEXO-AI
python3 nexo_ai.py "¿Qué geometría exige QSA?" Citron-300/sparse-qsa-auditoria.md
python3 NEXO/ineditas6/replay.py
python3 benchmarks/v2/evaluate.py --check
python3 -m unittest discover -s tests -v
```

Use `--root /path/to/corpus` for your documents and `--complete` to read full sources. Input paths must remain inside that corpus. Source fragments carry file and line references. Selections are partial: check original evidence when a claim matters or a result seems incomplete.

For optional local model selection, start your own compatible inference server exposing `/v1/models` and `/v1/chat/completions` on loopback. Default port is 8090; set `NEXO_PORT` or `NEXO_MODEL` when needed:

```sh
python3 nexo_ai.py --local-selector "¿Qué geometría exige QSA?" Citron-300/*.md
```

The opt-in command does not start or stop a GPU process; the operator must ensure the local server has exclusive resources when necessary. No API keys, model weights, subscriptions or cloud accounts are needed for the offline replay.

## Documentation

- [Research history and verified results (ES)](docs/investigacion.md)
- [Methodology, limitations and replication (EN)](docs/methodology.md)
- [AMD/NVIDIA portability and validation plan](docs/portability.md)
- [Frozen evidence benchmark and measurements](NEXO/ineditas6/)
- [Attribution and third-party components](NOTICE.md)

The corpus contains six technical audit notes and a 12-question bank. Recorded local-model indices are included; offline replay checks them against the original source locations. A fresh live run can differ. Release code retains the tested lexical selector and safeguards; the public CLI uses an explicit local endpoint rather than private GPU/process controls.

## Español

NEXO-AI reduce el contexto antes de consultar una IA. Conserva referencias, números, riesgos e incertidumbres; selecciona fragmentos literales y amplía el contexto cuando hay dudas. Ofrece búsqueda CPU independiente del hardware, con selección opcional por Qwen/Swift local. El resultado del banco congelado es 12/12 en recuperación de evidencia, con 90,72% menos tokens de evidencia usando Swift. **No hemos demostrado un ahorro equivalente en la cuota de un servicio en la nube.** La investigación permanece abierta a réplicas y mejoras.

Licensed under MIT for the original NEXO-AI code. Citron-derived snippets retain the separate upstream MIT notice. See NOTICE.

## Offline preflight (manual opt-in)

Before opening a paid chat, run:
```sh
printf '%s' 'suma 7 y 12' | python nexo_preflight.py
printf '%s' 'Explain the methodology' | python nexo_preflight.py --assistant claude --evidence docs/methodology.md
```
Exact local results need no assistant call. Other tasks produce a reviewable handoff for ChatGPT, Claude or Gemini; the assistant flag only labels the destination. Nothing is sent or stored, no model is launched, and sources are explicit. Review evidence for confidential content before manually sharing it. This is a CLI, not an interception of native chat UIs. See [100-case retrospective check](benchmarks/retrospective/) for results and limitations.

### Prospective cost ledger (opt-in, private)

Use a private database outside the repository. Start before routing; close every job including failures, after checking the same acceptance rubric. All charges and corrections for retries belong to that job. No prompt, result or evidence is saved. No usage export or energy is automatically inferred.

```sh
# Routed arm registers automatically before classification:
printf '%s' 'suma 7 y 12' | python nexo_preflight.py --ledger "$HOME/.nexo-ledger.db"
# Baseline arm: only enroll when you already intend to use the baseline workflow.
python nexo_ledger.py --db "$HOME/.nexo-ledger.db" start --arm baseline
# Replace ID with the printed job ID; confirm correctness first.
python nexo_ledger.py --db "$HOME/.nexo-ledger.db" finish ID --route cpu --accepted yes --calls 0 --corrections 0 --billing offline
python nexo_ledger.py --db "$HOME/.nexo-ledger.db" report
```

Use `--billing subscription` for flat subscriptions; no per-task charge is inferred. For metered calls, enter actual reconciled charges with `--billing metered --billed-usd AMOUNT`. Enter measured electricity cost with `--energy-usd AMOUNT`; otherwise it remains unknown. The report includes failed tasks in the cost numerator, separates pending jobs and does not claim causal savings. Use a private database per experiment; keep the independent rubric and comparison assignments in the experiment record. Do not create extra paid calls merely to populate the ledger.

For multiple assistants sharing one private database, specify `--agent astra` (or claude, gemini, deepseek, qwen, mario, other) when starting or preflighting. Use `report --by-agent` for breakdowns. Use `--calls unknown` and `--corrections unknown` when counts cannot be observed (never substitute zero). Existing databases migrate automatically; unspecified legacy records remain separate. Rows count agent work units, not deduplicated user tasks. Keep the database outside the public repository.

Reports include route counts, accepted and offline-accepted proportions of **closed** work units, telemetry coverage counts, and elapsed wall time to closure (including waits and verification; not compute time). Pending jobs are separate. These are observational metrics, not estimates of avoided paid calls.
