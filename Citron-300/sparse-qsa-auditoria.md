# Auditoría del path sparse / QSA (`attention_selection`, `qwen4.rb:713-760`) — completada

## Cuándo activa
`attention_selection(x)`: `return super if @capacity <= meta('attention.indexer.top_k')` → el path sparse (QSA) activa solo cuando **`@capacity > indexer.top_k = 2048`**. Con el benchmark (context 32768 > 2048) → **sí se usa el path sparse** en esta corrida.

## Geometría QSA (soportada por metadata exacta)
`raise 'unsupported QSA geometry' unless pool == 4 && width == 128 && heads == 4 && budget % pool == 0`
- `pool = compress_ratios[layer]` debe ser **4** (pooling de claves por factor 4).
- `width = attention.indexer.key_length = 128` ✓, `heads = attention.indexer.head_count = 4` ✓.
- `budget = attention.indexer.top_k = 2048`, `2048 % 4 == 0` ✓.
- `raise ... unless (head_count / head_count_kv) % 4 == 0` → `(16/2)=8`, `8%4==0` ✓ (4 query heads por KV head).
→ La geometría QSA **está soportada** para este target (no cae al path denso).

## Pipeline QSA (multi-kernel)
1. `blocks = (capacity+pool-1)/pool = (capacity+3)/4` → pooling de claves por 4.
2. `q = indexer.q_proj(x)`, `k = indexer.k_proj(x)`; `query = alloc(width*heads=512)`.
3. op 5 (q_norm), op 29 (k_norm + ring build), **op 45** (verification rows construyen rings en paralelo).
4. `pooled = reserve(blocks*width/2)`; op 30 = **pool score** (query × pooled → scores), grid `[(blocks+3)/4, 512].min`.
5. `selected = alloc(budget/pool+1 = 513)`; op 35 (scores→bins), op 31 (scores→selected/last/bins/ranked), ops 39/40 (ranked, tiles256).
6. `select_dispatches` (`qwen4_select.comp`) + cutoff.
7. Kernels: `qwen4_pool(_prompt)`, `qwen4_sparse_qk/tiles/matrix(_end)`, `qwen4_gate_select`, `qwen4_select`, `qwen4_cutoff`, `qwen4_sparse_end` (~9 kernels).

## Qué optimiza (y por qué "ya optimizado" se sostiene)
- **Pooling factor 4**: el score grueso es query × (claves pooled por 4) en vez de × todas las claves → reduce el score grueso de O(capacity) a O(capacity/4).
- **Selección en 2 etapas**: coarse (pool score → top `budget/pool=512` bloques pooled) → refine (selecciona claves reales dentro de los bloques elegidos) → `budget=2048` keys finales. Evita puntuar/refinar todas las claves.
- Es una optimización deliberada de QSA (Quad/cluster Sparse Attention) para contextos largos. La declaración "sparse ya optimizado" (#383) **se sostiene estructuralmente**.

## Riesgos / lo medible solo en GPU (no estático)
- **Overhead de kernel-launch**: el pipeline QSA son ~9 kernels (pool→qk→tiles→matrix→select→cutoff→end). En **decode (batch pequeño)** el launch overhead puede dominar el trabajo ahorrado por pooling; en **prefill (batch grande)** el pooling sí ahorra trabajo. Si decode usa QSA con batch pequeño, podría perder → medir decode vs dense para ctx>2048 (cola GPU).
- `compress_ratios` es **por capa** (`fetch(@layer)`): si alguna capa tiene pool≠4, esa capa cae al path denso (`return super`) → mezcla de paths. Verificar que todas las 41 capas tengan pool=4 (metadata `attention.compress_ratios` array, no extraída).
- El refine (seleccionar claves reales de los bloques pooled) añade un pass; su coste vs el ahorro = GPU.

## Veredicto estático
El path sparse/QSA es una **optimización real y correcta** (pooling×4 + selección 2 etapas) para contextos >2048, geometría soportada por la metadata exacta (top_k=2048, width=128, heads=4, pool=4, head_ratio%4=0). No hay un win barato estático evidente; la única duda medible es el **overhead de ~9 kernels en decode batch-pequeño** vs el ahorro de pooling → cola GPU (medir decode dense-vs-QSA para ctx>2048).

`git -C ~/Documentos/citron-src status --short` = solo untracked (BRIEF-*.md, diagnostico-rdna4/, diagnostics/bench-dispatch-overhead, models/). CPU-only, cero GPU.
---
## CORRECCIÓN (#400, doble check estructural) — arquitectura híbrida
- Las capas "pool=0" NO son attention denso: son **recurrentes (DeltaNet/SSM, sin KV)**. Path SSM distinto verificado en código: `qwen4.rb:948-959` (ssm_conv1d, ssm_beta_alpha, ssm_a, delta_state), schedule_delta, qwen4_delta_wave/prompt.
- Split real (gguf-py de Claude, autoritativo): **30 DeltaNet + 11 attention (3,7,11,…,39,40)**, compress_ratios=4 en esas 11 → **QSA cubre 100% de la attention** (no 24%).
- KV corregido: solo 11 capas de attention tienen KV → **~11.8 KB/token (~0.36 GiB/32K)**, no 21.8 (mi cifra asumía 41 capas, ~2× inflada).
- Límite honesto: mi parser estático de recurrent_layers salió desalineado/garbage → índices exactos tomados de gguf-py (Claude), no de mi parser.
