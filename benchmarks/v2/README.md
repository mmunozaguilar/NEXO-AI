# 100-question adaptive retrieval benchmark (v2)

The bank was authored and frozen in commit `9faabaf`, before implementing the scope router in `0eff811`. It includes 10 explicitly fictional engineering dossiers, 80 direct questions, 10 multi-fact questions and 10 cross-document questions, plus six existing public technical audit documents as distractors. Queries are Spanish/English and documents are English. The author of the bank and router is the same; this is a frozen synthetic benchmark, not independently authored or sampled. The bank is public after publication; do not reuse it as a new held-out test.

## First frozen run

Each question requires exact source lines (some require two). All methods receive the same 16 files. A result counts only if every required source line is retained at its correct file/line. We measure retrieval, not generated answers or executable code quality.

| Method | Coverage | Evidence tokens | Token reduction vs full |
|---|---:|---:|---:|
| Full corpus | 100/100 | 927,500 | 0% |
| Historical NEXO lexical | 57/100 | 61,273 | 93.39% |
| BM25 top-3 chunks | 44/100 | 24,196 | 97.39% |
| TF-IDF cosine top-3 chunks | 43/100 | 22,313 | 97.59% |
| Adaptive source routing | **100/100** | **361,006** | **61.08%** |

Adaptive retained all 80 direct, 10 multi and 10 cross-source checks; it routed to explicit whole files in 63 cases and expanded to full corpus in 37 (35 uncertain scopes and 2 ambiguous comparisons). This trades aggressive compression for coverage. It does not estimate probability of correctness. Explicit names can still miss implicit cross-document dependencies; use full mode if appropriate.

Sparse baselines use identical chunking and top-k=3, with no bilingual embedding model or query expansion. Their low coverage is specific to this setup; it is not a claim of superiority over all BM25/RAG configurations. The earlier 12-case Swift experiment (90.72% reduction) is a different corpus, not a directly comparable result.

```sh
sha256sum -c benchmarks/v2/frozen.sha256
python3 benchmarks/v2/evaluate.py --check
python3 -m unittest discover -s tests -v
```

To reproduce tokenizer counts use the original GGUF vocabulary and the counter described in [methodology](../../docs/methodology.md), then run `python3 benchmarks/v2/evaluate.py --counter /path/to/nexo-count /path/to/original.gguf`. The non-check form replaces results with the new run.

A dense BGE-M3 CPU-only runner is provided (`semantic.py`, local Ollama); the local endpoint was inaccessible from the test environment, so no dense-semantic score is reported. An opt-in 200-request local end-to-end extractive QA harness (`live_qa.py`) is provided; it has not been run because the GPU is reserved for separate drafter training. It scores exact evidence quotes, not free-form code or reasoning. Run on an exclusive local server, not a cloud endpoint.

## Reproducibility and limitations

See results.json, results.csv, frozen.sha256, bank.json and corpus/. No cloud or model inference was used for the measured five retrieval routes. No credits were purchased. An account-usage API remained unavailable (-32000); independent cloud contexts, quota savings and GPU portability remain unverified. Synthetic benchmark and one implementation, not a population-level guarantee.
