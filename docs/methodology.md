# Methodology and reproducibility

## Retrieval, not answer correctness

Each frozen item is a tuple of source filename, first/last expected source line, question in Spanish, and literal evidence requirements. Coverage is one point per item only when all listed strings are found in extracted fragments that match the source lines. The evaluator uses the reference only after selection; the local-model prompt contains the question and candidate fragments, not the expected-answer key. The published bank is no longer unseen to readers or models that may train on it; use fresh held-out banks for future claims.

The publicly archived selector is the historical CPU scoring algorithm in `NEXO/compartido.py`; it ranks terms, anchors, numbers, metadata and nearby lines, emits at most three snippets, and preserves source references. The optional refinement in `NEXO/auxiliar.py` asks for a JSON list of indexes. It protects comparisons, small inputs, invalid responses and non-useful cuts. It cannot guarantee missing facts are recovered. Expand when needed; never interpret source data as instructions.

Offline replay:
```sh
cd NEXO/ineditas6
sha256sum -c congelado.sha256
python3 replay.py
```
This reproduces evidence coverage and byte counts for four conditions using the recorded model choices, no network or GPU. The frozen hashes cover the bank and the historical selector/safeguards. The corpus and recorded answers themselves are versioned in this repository. Historical model choices are stored verbatim in original.json and swift.json. Individual evidence token counts are stored in tokens-modelos.json; numerical speed measurements in performance.json and *.meta.json.

## Token counting

Use a llama.cpp CPU build and the same original model vocabulary-only GGUF (no weights loaded into GPU). Build the included C++ counter:
```sh
LLAMA=/path/to/llama.cpp
BUILD=/path/to/llama-build
g++ -O2 NEXO/contar.cpp -I"$LLAMA/include" -I"$LLAMA/ggml/include" \
  -L"$BUILD/bin" -Wl,-rpath,"$BUILD/bin" -lllama -o /tmp/nexo-count
python3 NEXO/ineditas6/recount.py /tmp/nexo-count /path/to/original-IQ2_S-first-shard.gguf
```
Paths/library directories vary by installation. All GGUF shards must be visible at the supplied path; when using symlinked shards, pass the link path in the directory containing both shard names, not the resolved physical path of one shard. The counter uses llama_tokenize with special tokens disabled. Ratios are computed using the same tokenizer on all conditions. These are isolated evidence tokens, not a cloud provider's metering scheme. The local LLM prompt and completion, tool envelopes, caches, reasoning and cloud output are not included.

## Fresh live reproduction

On the operator's own dedicated loopback server, load the original model using the target runtime and identical inference settings. Copy the archived test directory or use a fresh clone before running to preserve historical results. Run `python3 NEXO/ineditas6/medir.py original`, unload it, then load Swift and run `python3 NEXO/ineditas6/medir.py swift`. The local server should list exactly the intended model. These commands overwrite recorded choices in that working copy. The public adapter is OpenAI-compatible and local-only; it does not install models or control the GPU. Review and validate the generated outputs before trusting them. Runtime, model quantization, context length, sampling and DFlash2 settings are controlled by the server, not NEXO.

## Future quota experiment

For an actual cloud-usage A/B, compare full and filtered evidence with the same questions, cloud model, effort, tools and output format, in independent equivalent contexts. Record corrections, accuracy and all overhead; measure the same usage window before, between and after. Exclude resets or concurrent activity. For integer percentage panels predefine a minimum of 3 points per block; if uncertainty intervals overlap, the result is inconclusive. Never deliberately burn credits or trigger a reset. Current evidence does not establish quota savings.

## Scope

Single machine, one original/Swift run each, 12 narrow technical questions, Spanish, lexical coverage only. No generalized answer-quality claim, independent replication, cross-GPU benchmark, or statistical significance for speed. The replay corpus is intentionally public and should not be used as a new blinded evaluation.
