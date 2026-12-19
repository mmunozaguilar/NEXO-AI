# Auditoría del path verify/commit (DFlash2 speculative, `dflash2.rb`)

## Lógica
- **`AdaptiveWindow`** (greedy): estima probabilidad de llegar a cada propuesta, intercambia prefijo comprometido esperado vs coste de ronda medido. `RELATIVE_COST=[1.0,1.20,1.25,1.31,1.52,1.72,1.75,1.69]`. `choose()` = argmax de rates (expected/cost). `observe(accepted,seconds)` actualiza costs/hits (EMA 0.97).
- **`CausalAdaptiveWindow`** (sampling temp>0): ventana de parada **estrictamente causal** — decide incluir posición i ANTES de `Sampling.draw(q_i, draft_rng)` usando solo EMAs de rondas pasadas + confidences ya dibujadas 0..i + confidence pre-draw de q_i. **Nunca inspecciona filas futuras del lattice** → rejection sampling **preserva la distribution p exacta del target**.
- `seed_costs` desde `CITRON_DFLASH2_COSTS`. `begin_round`/`continue?(i,confidence,width,cutoff)`: dibujar+keep token i o parar.
- **i==0: nunca parar en n=0** (toda ronda speculative en verify width>=2 → target p invariante, evita kernel decode scalar width-1).
- warmup (12 rondas): `confidence >= cutoff`. Tras warmup: `stop_rate=expected/cost(i)`, `s=survival*bin_prob(confidence)`.
- **commit(id)**: indexa solo tokens confirmados (prompt + aceptados), nunca sufijos rechazados.

## Coste identificado
- **No hay win de eficiencia en la lógica** — es un heurístico de tradeoff (ancho adaptativo intercambia prefijo comprometido vs coste de ronda). Correcto (rejection sampling preserva p exacta).
- El **ancho adaptativo (CausalAdaptiveWindow) es la fuente de nondeterminism** (#398: depende del reloj medido `observe(good,t4-t0)` → ancho variable → lotes distintos → orden de sumas float → token empatado flipa). **No es bug de producción** (greedy sigue argmax válido), solo no bit-reproducible. `CITRON_DFLASH2_RELOJ_FIJO=1` → determinista.
- El verify GPU-side (kernels `qwen4_verify_delta` etc.) es donde se mide el coste real (cola Claude).

## Veredicto estático
El path verify/commit (DFlash2) es **correcto** (causal adaptive window + rejection sampling preserva p exacta + commit de aceptados). **No hay win de eficiencia estático** (heurístico de tradeoff). El ancho adaptativo = fuente de nondeterminism (#398, reloj, no bug). El coste real del verify es GPU-side (kernels). Medible GPU: coste del verify kernel (cola Claude).

`git -C ~/Documentos/citron-src status --short` = solo untracked (BRIEF-*.md, diagnostico-rdna4/, diagnostics/bench-dispatch-overhead, models/). CPU-only, cero GPU.