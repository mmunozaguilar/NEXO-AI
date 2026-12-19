"""Authored synthetic technical cases. Run only to reconstruct the frozen benchmark."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
# Each record gives a heading, source fact paragraph, independently phrased question.
cases={
"aurora-cache":[
("Expiration","Aurora entries expire after 45 seconds. Stale reads may last another 12 seconds, but not for billing keys.","¿Cuánto dura una entrada de Aurora y cuál es la excepción al período de gracia?"),
("Capacity","Shard capacity is 2400 entries; reserve 160 slots for invalidations. Eviction starts at 2240 entries.","At what occupancy does Aurora start eviction, and why is the full shard not usable?"),
("Stampede","A single leader refreshes a missing key under a 350 ms lease. Followers retry once with jitter of 17–31 ms.","¿Cómo evita Aurora que varios clientes regeneren simultáneamente una clave? Incluya los tiempos."),
("Hashing","Keys are normalized with Unicode NFC before SHA-256. Do not lower-case customer identifiers.","What canonicalization precedes the Aurora hash, and which transformation is prohibited?"),
("Failure","After three consecutive upstream errors, Aurora serves an explicitly marked stale value for read-only requests; writes return 503.","Tras tres errores seguidos, ¿cómo se diferencian las lecturas de las escrituras?"),
("Metrics","The cache-hit numerator excludes negative-cache responses. The denominator includes all eligible read lookups.","¿Cómo se calcula el indicador de aciertos de Aurora cuando hay respuestas negativas?"),
("Invalidation","The invalidation sequence is monotonically increasing per tenant; gaps trigger a full resync, not speculative replay.","What must Aurora do when an invalidation sequence has a gap?"),
("Memory","The memory alarm is 720 MiB sustained for 20 seconds; the alarm alone never flushes the cache.","¿Cuál es el umbral y la duración de la alerta de memoria, y qué no debe hacer el operador?")],
"brisa-queue":[
("Delivery","Brisa uses at-least-once delivery, with deduplication by event_id for 18 hours.","¿Qué garantía de entrega ofrece Brisa y durante cuánto tiempo conserva la deduplicación?"),
("Backoff","Retry delays are 2, 7, 19 and 43 seconds; fifth failure enters the dead-letter queue.","List the Brisa retry schedule and the final failure behavior."),
("Ack","Acknowledge only after the database transaction commits. A timeout is not proof of failure.","¿En qué instante se confirma un mensaje y qué no puede inferirse de un timeout?"),
("Lease","Visibility lease is 75 seconds and renews every 25 seconds while a worker is active.","¿Qué duración tiene la invisibilidad de un mensaje y cómo se mantiene durante trabajo activo?"),
("Ordering","Messages preserve per-account order only, never global chronological order.","Is Brisa ordering global or scoped, and what is the scope?"),
("Backpressure","Pause intake above 900 unacknowledged jobs; resume below 630.","¿Cuándo se detiene y cuándo se retoma la entrada de tareas?"),
("Poison","The dead-letter envelope retains schema_version, event_id and failure_class, but strips the raw customer payload.","¿Qué conserva y qué elimina la envoltura de una tarea envenenada?"),
("Shutdown","Drain running jobs for 18 seconds. Return unacknowledged jobs to the queue instead of marking success.","What is the safe Brisa shutdown procedure for unfinished jobs?")],
"cobalt-deploy":[
("Canary","Cobalt starts at 3% traffic for 11 minutes, then advances to 25% only after health gates pass.","¿Cuál es la etapa inicial del despliegue Cobalt y cuándo avanza?"),
("Rollback","Rollback if error rate exceeds baseline by 0.8 percentage points for four consecutive 1-minute windows.","What exact error-rate condition triggers rollback?"),
("Schema","Migration is expand then contract. Old readers must support the new nullable column for at least 48 hours.","¿Qué secuencia usa Cobalt para migraciones y qué compatibilidad temporal exige?"),
("Artifact","Artifacts are pinned by SHA-256 digest; a mutable tag is not accepted as provenance.","How does Cobalt identify deployment artifacts, and what is insufficient?"),
("Readiness","Readiness probes run every 6 seconds; three failures remove the replica from traffic but do not kill it.","¿Qué frecuencia y consecuencia tienen los fallos de readiness?"),
("Freeze","No rollout may begin while a repair is active; emergency patch requires a written bypass decision.","¿Qué restricción existe durante una reparación y cómo se autoriza una excepción?"),
("Logs","Release records contain commit, artifact digest, approver role and UTC timestamp; never credentials.","Which fields must appear in the Cobalt release record?"),
("Recovery","Recovery is confirmed by 10 healthy minutes plus a synthetic write/read round-trip.","¿Qué dos comprobaciones acreditan recuperación tras rollback?")],
"delta-retention":[
("Hot","Delta retains hot events for 14 days and cold encrypted snapshots for 180 days.","What are the hot and cold retention periods in Delta?"),
("Delete","Deletion requests are applied within 9 business days; legal hold suspends only the affected record.","¿Cuál es el plazo de borrado de Delta y qué alcance tiene una retención legal?"),
("Encryption","Each archive uses a per-batch data encryption key wrapped by a separately managed key encryption key.","¿Cómo separa Delta la clave que cifra datos de la que la protege?"),
("Restore","A restore uses a quarantined namespace; integrity is checked against a manifest before promotion.","What location and validation precede restoration into production?"),
("Compaction","Compaction may merge immutable partitions, but must preserve tombstones until all replicas checkpoint.","¿Qué condición impide eliminar las marcas de borrado durante compactación?"),
("Audit","Audit entries keep record ID, action and policy version; payload content is never included.","¿Qué contenido recoge la auditoría de Delta y qué excluye?"),
("Test","Quarterly restoration samples 37 randomly chosen objects across all storage tiers.","How many objects and which tiers are included in the restoration test?"),
("Alert","A missing snapshot for two daily intervals raises a critical alert; no retention extension is automatic.","¿Cuándo se genera una alerta crítica de snapshots y qué decisión no es automática?")],
"ember-gpu":[
("Budget","Ember caps inference allocation at 12.8 GiB on its 16 GiB test card, leaving 3.2 GiB for other workloads.","¿Cuál es el presupuesto de inferencia Ember y cuánto reserva para otras cargas?"),
("Temperature","At 86 C hotspot sustained for 15 seconds, reduce batch from 512 to 256; never change voltage automatically.","What action follows the sustained Ember hotspot threshold, and which action is disallowed?"),
("Measurement","Prefill and decode are reported separately. Exclude model load time from kernel throughput, but include it in end-to-end latency.","¿Cómo distingue Ember las métricas de rendimiento de kernel y latencia total?"),
("Parity","Compare same quantization, inputs, sampling seed and context capacity. Any NaN invalidates the run.","What must be held constant when comparing Ember kernels and what invalidates a run?"),
("Queue","One exclusive GPU owner at a time; the lock expires after 12 minutes unless renewed.","¿Qué exclusividad y caducidad aplica Ember a una reserva GPU?"),
("Memory","KV cache uses 6-bit values in this synthetic configuration. The claim is not transferable to another model.","¿Qué precisión usa la caché KV del caso Ember y qué límite tiene la afirmación?"),
("Driver","Record device vendor, driver version, subgroup capabilities and runtime commit; do not infer support from vendor alone.","Which compatibility observations must be recorded before testing another card?"),
("Stop","Abort on three consecutive non-finite outputs or a device-lost error; preserve the first failing input.","¿Qué errores obligan a detener la prueba y qué evidencia debe preservarse?")],
"faro-access":[
("Sessions","Faro access sessions expire after 22 minutes idle or 6 hours absolute, whichever occurs first.","What two expiration limits apply to Faro sessions?"),
("Roles","Auditors have read-only access to the event journal; operators may restart workers but cannot alter audit history.","¿Cómo se separan los permisos del auditor y del operador?"),
("Tokens","Machine tokens are scoped to one service and rotate every 27 days. Never put them in repository history.","¿Qué alcance y rotación tienen los tokens de servicio?"),
("Recovery","Recovery uses a one-time code, expires in 8 minutes and cannot be reused after success.","What limits apply to Faro recovery codes?"),
("Logs","Log authentication outcome and a pseudonymous subject ID, never the secret or recovery code.","¿Qué datos se registran al autenticar y cuáles quedan excluidos?"),
("Revocation","Role removal invalidates active sessions within 40 seconds; do not wait for idle expiry.","¿Qué ocurre con las sesiones vigentes al retirar un rol?"),
("Approval","Privilege elevation requires approval from two distinct authorized reviewers, with a 30-minute duration.","What dual-control and time limit govern elevated access?"),
("Rate","Limit attempts to 8 per 10 minutes per account; response text must not reveal whether an account exists.","¿Qué límite de intentos aplica Faro y qué información no debe revelar el mensaje?")],
"granite-db":[
("Isolation","Granite uses serializable transactions for inventory reservations; read-only dashboards use snapshot isolation.","¿Qué aislamientos usa Granite para reservas y para paneles de lectura?"),
("Index","The orders lookup uses a composite index on (tenant_id, created_at, id); tenant_id must be the leading column.","Name the Granite lookup index columns in order."),
("Migration","Backfill runs in batches of 1800 rows and sleeps 250 ms between batches; pause above 65% replication lag budget.","¿Qué lote, pausa y límite de replicación tiene el backfill?"),
("Backup","A full backup is weekly, incremental every 4 hours. Restore objective is 90 minutes.","What schedule and recovery-time objective apply to Granite backups?"),
("Retries","Retry serialization failures at most twice with random delays of 20–80 ms, using a fresh transaction.","¿Cómo se reintenta un error de serialización sin reutilizar la transacción?"),
("Consistency","Inventory quantity cannot go below zero; the invariant is enforced inside the same transaction as reservation.","¿Dónde y cuándo se impide que el inventario quede negativo?"),
("Replica","Read replicas may serve reports only; reservation decisions always use the primary.","Which Granite queries may use a replica and which must not?"),
("Nulls","A missing tax code is NULL, not an empty string; migration must distinguish both existing forms.","¿Cómo se representa un código fiscal ausente y qué debe distinguir la migración?")],
"helios-testing":[
("Holdout","Helios freezes 60 unseen cases before evaluation; the tuning set is separate and never merged into holdout.","How does Helios separate evaluation from development?"),
("Scoring","Each task scores one only if every required fact matches the source and the unit is correct.","¿Cuándo recibe un punto completo una prueba Helios?"),
("Failure","An empty response counts as zero, even when the harness timed out; no missing rows are excluded.","¿Cómo puntúa Helios una respuesta vacía causada por timeout?"),
("Latency","Report median and p95 request latency including parsing, retries and validation.","Which latency percentiles and overheads are included?"),
("Repetition","Run five seeds for stochastic inference; keep temperature and model revision fixed.","¿Cuántas semillas usa Helios y qué parámetros no deben cambiar?"),
("Leakage","Test questions and gold answers are hashed before execution; any later edits invalidate blind status.","What check detects modifications after the Helios test was frozen?"),
("Coverage","A comparison has two required sources; a single-source partial match must score zero.","¿Cómo se califica una comparación respaldada por una sola de dos fuentes necesarias?"),
("Budget","Do not buy credits or force usage resets. If consumption is below measurement resolution, report inconclusive.","What should happen if the usage meter cannot resolve a difference?")],
"iris-scheduler":[
("Priority","Iris priorities are 0–4, with 4 highest. An aging increment applies after 70 seconds waiting.","¿Qué rango de prioridades utiliza Iris y cuándo envejece una tarea?"),
("Concurrency","At most 6 CPU tasks and 1 GPU task may run concurrently; jobs declare resource class.","What concurrency limits apply to CPU and GPU jobs?"),
("Deadline","A missed deadline marks the job late, not failed. Cancellation is a separate explicit operation.","¿Cómo distingue Iris una fecha límite incumplida de una cancelación?"),
("Fairness","Reserve one CPU slot for interactive tasks whenever the background queue exceeds 14 jobs.","When does Iris reserve interactive capacity, and how much?"),
("Recovery","Persist the job state before launch. On restart, reconcile running identifiers against live processes.","¿Qué pasos evitan perder el estado al reiniciar el planificador?"),
("Locks","A GPU reservation belongs to its owner, not the client connection. Other owners cannot renew or release it.","¿A quién pertenece el candado GPU y quién puede modificarlo?"),
("Timeout","Send TERM first, wait 9 seconds, then escalate only to the same verified process group.","What is the Iris timeout shutdown sequence?"),
("Clock","Relative deadlines use monotonic time; wall clock is recorded for human-readable audit.","¿Qué tipo de reloj usa Iris en plazos relativos y para qué guarda hora civil?")],
"jade-pipeline":[
("Input","Jade validates manifest_version 3 and rejects input batches larger than 120 MiB.","What version and input-size gate apply to Jade?"),
("Transform","Normalize decimal fields with exact base-10 arithmetic; binary floating-point rounding is forbidden for totals.","¿Qué aritmética exige Jade para cantidades decimales?"),
("Output","Write to a temporary file, fsync it, then atomically rename within the same filesystem.","How does Jade commit a completed output safely?"),
("Idempotency","The result key is source digest plus transform revision; retries never append to an existing result.","¿Qué determina la clave idempotente y qué acción queda prohibida al reintentar?"),
("Quarantine","Rows with unknown units are quarantined individually; valid rows continue and the count is reported.","¿Qué hace Jade con filas de unidades desconocidas y con filas válidas?"),
("Checksum","Check SHA-256 against the signed manifest before parsing; any mismatch aborts the whole batch.","Which verification precedes parsing and what follows a mismatch?"),
("Window","A 15-minute processing window closes at UTC boundaries; late arrivals are stored for the next window.","¿Cómo delimita Jade la ventana temporal y qué hace con llegadas tardías?"),
("Report","Report accepted, quarantined, duplicate and rejected counts, plus the transform revision.","What summary fields make a Jade run auditable?")],
}
compound=[
("aurora-cache","¿Cómo se combinan la expiración y la política de error de Aurora para una escritura? Explique ambos límites.",["Expiration","Failure"],"brisa-queue","Compare la protección frente a trabajo duplicado en Aurora y Brisa: incluya concesión de regeneración y deduplicación.","Stampede","Delivery"),
("brisa-queue","Un trabajador se apaga antes de confirmar. ¿Qué establecen las reglas Ack y Shutdown de Brisa?",["Ack","Shutdown"],"cobalt-deploy","Contraste la parada de entrada de Brisa con la retirada de réplicas de Cobalt: umbrales y consecuencias.","Backpressure","Readiness"),
("cobalt-deploy","¿Cuáles son los criterios de rollback y recuperación de Cobalt? No confunda los umbrales.",["Rollback","Recovery"],"delta-retention","Compare la recuperación de Cobalt con la restauración de Delta: qué verificaciones previas a promoción requieren.","Recovery","Restore"),
("delta-retention","Para una solicitud de borrado durante compactación, ¿qué límites de tiempo y preservación deben respetarse?",["Delete","Compaction"],"ember-gpu","Compare la política de alertas de snapshots de Delta con la alerta de temperatura de Ember; indique qué acciones son automáticas.","Alert","Temperature"),
("ember-gpu","¿Qué constantes de paridad y condiciones de parada exige una prueba Ember?",["Parity","Stop"],"faro-access","Compare la caducidad de la reserva exclusiva Ember y los límites de sesiones Faro; detalle los tiempos.","Queue","Sessions"),
("faro-access","Si se pierde un rol durante una sesión elevada, ¿qué exigen revocación y aprobación?",["Revocation","Approval"],"granite-db","Contraste los permisos de auditor Faro con las rutas de consultas Granite que admiten réplica.","Roles","Replica"),
("granite-db","¿Cómo se combina el aislamiento de reservas con el invariante de inventario Granite?",["Isolation","Consistency"],"helios-testing","Compare los reintentos de transacciones Granite con cómo puntúa Helios un timeout.","Retries","Failure"),
("helios-testing","¿Cómo se protege la separación entre el banco Helios y los cambios posteriores? Incluya tamaño y huella.",["Holdout","Leakage"],"iris-scheduler","Compare cómo se trata un timeout en Helios con la terminación de tareas en Iris.","Failure","Timeout"),
("iris-scheduler","Para ejecutar tareas de GPU Iris, ¿qué límites de concurrencia y propiedad del candado se aplican?",["Concurrency","Locks"],"jade-pipeline","Contraste la persistencia de estado Iris al reiniciar con el compromiso atómico de salida Jade.","Recovery","Output"),
("jade-pipeline","¿Qué control previo al análisis y qué cuarentena aplica Jade si hay entradas defectuosas?",["Checksum","Quarantine"],"aurora-cache","Compare el identificador idempotente Jade con la normalización de claves Aurora.","Idempotency","Hashing")
]
bank=[]; sections={}
for name,rows in cases.items():
    doc=D/"corpus"/(name+".md")
    lines=[f"# {name} — synthetic engineering dossier","","This is an invented scenario, not a real product or measurement.",""]
    for title,body,q in rows:
        lines.extend([f"## {title}",body,""])
        sections[(name,title)]={"file":f"benchmarks/v2/corpus/{name}.md","line":len(lines)-1,"text":body}
        bank.append({"question":q,"category":"direct","required":[sections[(name,title)]]})
    doc.write_text("\n".join(lines)+"\n")
for name,q,own,other,cq,a,b in compound:
    bank.append({"question":q,"category":"multi","required":[sections[(name,k)] for k in own]})
    bank.append({"question":cq,"category":"cross","required":[sections[(name,a)],sections[(other,b)]]})
assert len(bank)==100 and len({r["question"] for r in bank})==100
# Deterministic permutation fixed before evaluation; no sorting by outcome.
import random
random.Random(20261219).shuffle(bank)
for i,r in enumerate(bank,1): r["id"]=i
(D/"bank.json").write_text(json.dumps(bank,ensure_ascii=False,indent=2)+"\n")
files=sorted((D/"corpus").glob("*.md"))+[D/"bank.json"]
# Six original public audit docs added as distractors, not gold evidence.
files+=sorted((D.parents[1]/"Citron-300").glob("*.md"))
(D/"frozen.sha256").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(D.parents[1])}\n" for p in files))
