# Auditoría del kernel `attention_tile.comp` (attention de las 11 capas; path denso ctx≤2048 + sparse)

## Estructura (`layout(local_size_x=256)`, 16 posiciones/tile)
- **Variant QWEN4_SPARSE:** `head=4*gl_WorkGroupID.z` → **4 query heads comparten cada K/V gather** (`dot4=vec4`, acumula 4 dots a la vez). `kvhead=head/repeat_heads`. Q.K: `for i=lane%16; i<dim; i+=16: key=cached(p.k,base+i); for h<4: dot4[h]+=key*Q(...)`. Reduction: `subgroupClusteredAdd(dot4,16)*inversesqrt(dim)`. Softmax: `subgroupClusteredMax(score,16)`, `exp(score-mx)`. Value: `acc+=f*cached(p.v,...)` per dim. Output → partial buffer `(acc, maximum, sum)` por head (segundo pass de merge).
- **Variant non-sparse:** `head=gl_WorkGroupID.z` (1 head), score scalar, mismo softmax+value. KV vía `unpackHalf2x16` (half precision).
- **KV decode:** `cached(base,at)`: sparse dim==256 → `cache_value(base+(at/256)*Q8_HEAD_WORDS, at%256)` (Q8, `qwen4_kv.glsl`); else `unpackHalf2x16(w[block]).x * float(bitfieldExtract(...))` (half + scale byte).
- shared: `factors[16]` (vec4) / `scores[16]`, `maximum`.

## Optimizaciones ya presentes
- **Amortización 4 heads (sparse):** gather K/V una vez, usado por 4 query heads (`dot4`) → reduce gathers de K/V 4×.
- **Reducciones clustered:** `subgroupClusteredAdd/Max(…,16)` (RDNA4 clustered reduction, eficiente).
- **Q8 KV** (`cache_value`, Q8_HEAD_WORDS=68) para dim==256 sparse.
- Output a partial buffer (acc/maximum/sum) → merge en segundo pass (softmax global por tile).

## Coste identificado (palanca = KV Q4 repack #387)
- El decode de KV **por elemento** en los loops internos (K: `cached(p.k,...)` ×16 iter/lane; V: `cached(p.v,...)` ×count) es el coste de attention-KV. Con Q8 (68 words/head) el decode es barato pero multiplica por dim. → **KV Q4 repack (#387)** reduciría este decode (~47% menos bytes/decode) → payoff attention-KV. Ya diseñado (#387), prio baja (V-Q4 descartado por calidad).

## VGPR / ocupación
- regs principales: `dot4=vec4`, `acc=vec4`, `sum=vec4`, `score`, `f`, `key`, loop vars → modesto (~20-30 VGPR estimado). `local_size_x=256`, shared factors[16] (256 B). No hay presión de VGPR evidente (no holding de 8 QuantBlocks como segment_prompt). Ocupación probably OK. Medible solo en GPU (compilar + VGPR real).

## Veredicto estático
`attention_tile` está **correcto y optimizado** (amortización 4 heads, clustered reduction, Q8 KV, partial-buffer merge). **No hay win barato estático** salvo el decode de KV por elemento → **KV Q4 repack (#387)** (ya diseñado, prio baja). VGPR modesto (no es el cuello del prefill, ese es segment_prompt). Medible GPU: VGPR real + payoff KV Q4 en attention (cola Claude).

`git -C ~/Documentos/citron-src status --short` = solo untracked (BRIEF-*.md, diagnostico-rdna4/, diagnostics/bench-dispatch-overhead, models/). CPU-only, cero GPU.