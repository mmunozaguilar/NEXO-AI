# Auditoría estática del path MoE (`prepare_prompt_workspace`, `qwen4.rb:242-256`)

## Dispatch de expertos (metadata exacta: expert_used_count=8, expert_count=256)
```ruby
jobs = @batch * meta('expert_used_count')          # = batch × 8 (cada token → 8 expertos)
@expert_tile = batch>=512 ? 16 : batch>=64 ? 4 : 1  # tile por batch
@ordered_jobs = (jobs + 256 * (@expert_tile-1)) / @expert_tile * @expert_tile  # reserve c/padding
if @batch >= 8 && meta('expert_count') == 256
  @expert_order = reserve(@ordered_jobs)            # mapea job-slot → experto
```

## Padding (el waste de #381, caracterizado estáticamente)
- Cada uno de los **256 expertos** puede requerir hasta `(tile-1)` slots de padding para alinear a tile completo (necesario para el kernel WMMA por tiles).
- Reserve upper-bound = `256 * (tile-1)`.
- **Benchmark (CITRON_PREFILL_BATCH=1024 ≥ 512 → tile=16):** jobs = 1024×8 = **8192**; reserve `ordered_jobs = (8192 + 256×15)/16×16 = 12032`; **padding upper-bound = 3840 slots (~32% de 12032)**.
- Batch≥64 → tile=4 → padding upper-bound = 256×3 = 768. Batch<64 → tile=1 → padding=0.

## Matiz importante (no es todo waste)
- El `ordered_jobs` es un **reserve conservador (worst-case)**, no necesariamente todo desperdiciado: el padding real depende de la **distribución de jobs por experto** (data-dependent). Si los expertos tienen ~32 jobs (8192/256=32, múltiplo de 16), el padding real es menor que el upper-bound 3840.
- El padding existe porque cada experto debe ocupar un múltiplo de `tile` (kernel WMMA por tiles de 16). Los slots vacíos de tiles parciales = compute desperdiciado (si el kernel los procesa) o slots reservados sin usar.

## Tradeoff tile (decisión de tuning, solo medible en GPU)
- tile grande (16) → mejor eficiencia WMMA pero más padding (32% upper-bound para batch=1024).
- tile chico (4/1) → menos padding pero menos eficiencia WMMA.
- ¿tile=16 óptimo para batch=1024, o tile=8/4 mejor balance? → **cola GPU** (medir MoE prefill con tile 16 vs 8 vs 4, y el padding real por distribución de expertos).

## Veredicto estático
El dispatch MoE está **correcto y bien caracterizado**: jobs=batch×8 (expert_used=8 exacto), tile por batch, reserve c/padding worst-case 256×(tile-1). Para batch=1024/tile=16 el padding upper-bound es 3840 slots (~32%), pero el waste real es data-dependent (distribución de expertos). **No hay win barato estático**; la palanca real es el **tradeoff de tile** (WMMA efficiency vs padding) → medir en GPU (cola Claude, #381).

`git -C ~/Documentos/citron-src status --short` = solo untracked (BRIEF-*.md, diagnostico-rdna4/, diagnostics/bench-dispatch-overhead, models/). CPU-only, cero GPU.
---
## CORRECCIÓN (#400, perfil medido por Claude) — padding NO es palanca
- En prefill (IQ2_S, batch 1024) corre `segment_prompt` (solo jobs reales por experto), NO `qwen4_expert_tile*`. El 32% upper-bound es **reserva de memoria, no cálculo desperdiciado**.
- Decode/verify (batch 1–8) tile=1. → el tradeoff de tile no es palanca real aquí; queda fuera del roadmap de optimización.
