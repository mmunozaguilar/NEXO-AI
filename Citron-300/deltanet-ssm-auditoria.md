# Auditoría del path DeltaNet/SSM (`recurrent(x)`, `qwen4.rb:947-1000`) — lo distinctive del modelo híbrido

## Dims SSM (metadata exacta)
`width=ssm.state_size=128`, `kh=ssm.group_count=16`, `vh=ssm.time_step_rank=32`.
- `channels = width*(2*kh+vh) = 128*(32+32) = 8192`.
- `delta_state = recurrent_state(width*width*vh) = 128*128*32 = 524288 words = 2 MB` por (fila, capa).

## Pipeline recurrente (ops + kernels)
- `qkvz = matrix('attn_qkv_gate', x)`; `beta_alpha = matrix('ssm_beta_alpha', x)`.
- **op 1** (conv1d): `qkvz, filter(ssm_conv1d.weight), history(state channels*3) → conv`, grid `(channels+63)/64`.
- **op 2** (DeltaNet core): `conv, alpha, beta_alpha, dt_bias(ssm_dt.bias), ssm_a, delta_state → core`, grid `width*vh`.
- `gate=view(qkvz,channels)`; `normalized=norm(core,'ssm_norm',...)`; `gated=elementwise(24,gate,normalized,...)`; `output=matrix('ssm_out',gated)`.
- Kernels: **decode (rows==1)**: `qwen4_delta_scalar`. **Verification (rows>1)**: `qwen4_delta_input` (conv+coefficients+history snapshots) + `qwen4_verify_delta` (state unchanged) + `recurrent_commit` (aplica filas aceptadas). **Pack**: `qwen4_ssm_gate_q8` (head RMS norm + sigmoid gate + Q8 packing).

## Huella de memoria (hybrid: recurrent state vs attention KV)
- **30 capas recurrentes** → estado DeltaNet **~60 MB por secuencia (constante, no crece con ctx)**: `recurrent_state(width*width*vh)` persiste (se actualiza por token, tamaño fijo).
- **11 capas attention** → KV cache **~11.8 KB/token (crece con ctx)**: a 32K ≈ ~386 MB.
- → A ctx corto domina el estado recurrente (60 MB fijo); a ctx largo domina el attention KV (386 MB a 32K). El hybrid reparte memoria: recurrente = estado fijo, attention = KV creciente.

## Optimizaciones ya presentes (por qué no hay win barato estático)
- **Q8 packing** del gated (`qwen4_ssm_gate_q8`) → el state de salida se cuantiza Q8 (ahora memory).
- **Verification eficiente**: `qwen4_verify_delta` deja state unchanged + `recurrent_commit` solo aplica filas aceptadas → no recalcula todo el state en verify.
- `@recurrent_pack[normalized]`/`@recurrent_gated` (batch>=64) → reuse de gate/quantized.
- Decode usa `qwen4_delta_scalar` (kernel chico) vs verification `qwen4_delta_input`+`qwen4_verify_delta`.

## Veredicto estático
El path DeltaNet/SSM está **correcto y optimizado** (Q8 pack, verify commit, reuse). La huella de memoria es **inherente al hybrid**: estado recurrente fijo (~60 MB/seq) + attention KV creciente (~11.8 KB/token). **No hay win barato estático**; el estado DeltaNet (2 MB/layer/row, 60 MB/seq) es fijo por diseño de DeltaNet (no se reduce sin cambiar el algoritmo). Medible solo en GPU: si el `delta_state` (2 MB/layer) reserva VRAM excesiva en prefill batch-grande (SELECT_ROWS filas) → cola GPU.

`git -C ~/Documentos/citron-src status --short` = solo untracked (BRIEF-*.md, diagnostico-rdna4/, diagnostics/bench-dispatch-overhead, models/). CPU-only, cero GPU.