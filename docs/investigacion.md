# Investigación NEXO-AI · 17–19 diciembre 2026

## Objetivo

Reducir tráfico de contexto y lecturas repetidas sin ocultar decisiones, errores, unidades, riesgos ni incertidumbre. Es una capa de recuperación extractiva, no compresión de los pesos del modelo ni una promesa de ahorro de facturación. El modelo local propone índices; la aplicación controla los fragmentos devueltos y valida la evidencia. El asistente conserva la responsabilidad de verificar.

## Fase 1: lectura incremental y formato de mensajes (17 dic)

Se compararon 436 mensajes reconstruidos y se comprobaron seis campos por mensaje mediante codificación y decodificación reversible NEXO1. Una simulación de 83 lecturas, repitiendo ventanas de 30 mensajes, comparó enviar el historial repetido con enviar solo mensajes nuevos.

| Método | Tokens aproximados (vocabulario Qwen) |
|---|---:|
| Texto reconstruido de 436 mensajes | 288.073 |
| Formato NEXO literal | 278.232 |
| Formato con diccionario | 276.253 |
| Ventanas repetidas de 30 | 1.666.767 |
| Incremental original | 288.069 |
| Incremental NEXO | 284.713 |

El formato compacto por sí solo aporta poco frente al ahorro de no repetir mensajes. Un índice parcial no equivale al historial completo; solo se avanza un cursor por tema cuando se recibieron los originales completos. El corpus privado de mensajería no se redistribuye; la tabla conserva las cifras agregadas. La simulación no incluye envolturas MCP, instrucciones o facturación.

## Fase 2: recuperación de documentos (17–18 dic)

La batería inicial de 30 verificaciones obtuvo control positivo 30/30 y detección de omisiones 30/30. La reducción de tokens aproximados de las entradas fue de 12,36% (lite), 39,05% (full) y 48,46% (ultra), respecto a 3.770 tokens de la referencia. Esa prueba no mide la cuota real.

En un estudio de tráfico de herramientas, dos grupos mostraron reducción de tokens de texto 73,82% (30.333→7.940) y 56,09% (43.551→19.122); no son muestras aleatorias, y no equivalen a consumo en la nube.

Se implementaron búsquedas por identificadores técnicos, sinónimos para comparaciones, números escritos en español, fragmentos con encabezados, rutas y números de línea, selección extractiva, caché acotada en el prototipo y retorno conservador ante incertidumbre.

### Regresiones y lecciones (18–19 dic)

| Banco | Estado inicial | Tras ajuste / resultado |
|---|---:|---:|
| Inéditas 1 | 10/12 corpus | 12/12 tras ajuste |
| Inéditas 2 | 8/12 | 12/12 tras ajuste |
| Inéditas 3 | 8/12 | 12/12 tras ajuste; con selector Strata corregido también 12/12 |
| Inéditas 4 | 12/12 completo, 7/12 literal | 7/12 con selección Qwen: fallo de recuperación previo al modelo |
| Inéditas 5 | Medición live bloqueada | Conexión local rechazada; no puntuar inferencia |
| Inéditas 6 | 9/12 versión previa | 12/12 versión nueva con banco congelado |

Los bancos previos usados para ajustar no se presentan como validación inédita fuera de muestra. El banco 6 se congeló antes de ejecutar y se conserva con su corpus y huellas SHA-256; contiene 12 preguntas sobre seis auditorías. El fallo del banco 4 y las regresiones enseñaron que recortar un texto con evidencia ausente no recupera el hecho perdido. Las comparaciones, índices inválidos, respuestas vacías, fallos de red y recortes que eliminan poco conservan el contexto local.

## Fase 3: comparación Original / Swift (19 dic)

Equipo: AMD Radeon RX 9070 XT (16 GiB nominales), Ryzen 7 7800X3D, Linux, KDE/Wayland, Citron/Vulkan. Modelos Qwen4-35B-A3B GSQ-RCO IQ2_S original y Swift equivalente con DFlash2 Q4_K, confianza 0,5, razonamiento low, temperatura 0 y máximo de 2.048 tokens por consulta al selector. Ambas variantes arrancaron separadamente bajo reserva exclusiva; 11 llamadas sin historial por modelo, la pregunta 9 quedó conservada por regla de comparación.

| Ruta | Cobertura | Bytes | Tokens de evidencia | Reducción tokens |
|---|---:|---:|---:|---:|
| Completo | 12/12 | 262.956 | 82.476 | 0% |
| Literal CPU | 12/12 | 48.677 | 15.238 | 81,52% |
| Original | 12/12 | 32.462 | 10.182 | 87,65% |
| Swift | 12/12 | 24.346 | 7.655 | 90,72% |

22/22 llamadas devolvieron arrays JSON válidos. Original realmente recortó 9/11 y mantuvo las consultas 7 y 8 por límite de recorte; Swift recortó 11/11. La pregunta 9 pasó intacta en ambos. Swift entregó 24,82% menos tokens de evidencia que Original. Cada ruta se contó con el mismo vocabulario GGUF y sin tokens especiales. La lectura exploratoria previa con otro conteo de vocabulario había dado 85.008→15.694 tokens, 81,54%; no se mezclan bases.

| Métrica | Original | Swift |
|---|---:|---:|
| Tokens prefill total del selector local | 15.450 | 15.450 |
| Tokens decode total | 1.508 | 1.319 |
| Decode ponderado | 277,3 tok/s | 282,2 tok/s |
| Prefill + decode | 15,41 s | 14,58 s |
| Tiempo extremo a extremo MCP | 63,83 s | 63,22 s |

Una corrida por modelo. La velocidad extremo a extremo prácticamente coincide; no se declara una mejora de latencia estadísticamente demostrada. El ahorro de evidencia no incluye los tokens del selector local, sus instrucciones, la envoltura de herramientas ni la respuesta final.

## Investigación de Citron y RDNA4 relacionada

Resultados contextuales, no pruebas de portabilidad ni beneficios directos imputables a NEXO:

- Comparaciones cron (18 tests por corrida) entre Original y Swift: los A/B del 17–18 dic registraron Original 99/108, 155 s/corrida; Swift 98/108, 99 s/corrida. La calidad es próxima en esas seis corridas por modelo; el test 18 fue un punto débil. Se mantuvo Original para programación compleja y Swift para selección y tareas ligeras.
- Umbral DFlash2 de 0,35→0,5: 226,7→240,1 tok/s (+5,9%, cuatro semillas del mismo prompt), cron 50/54. Se sincronizaron los lanzadores; no se garantiza el mismo efecto en otros prompts o GPUs.
- DFlash2 verify: ancho 1 y escalar coinciden en bytes. Ancho 2 diverge antes del commit y no se detectó fuga entre filas en los casos probados. Frente a llama.cpp CPU cuantizado, ambas rutas tuvieron diferencias numéricas; una referencia CPU no constituye fp32 puro. El benchmark con tolerancia 4 pasó 29/29 casos, máximo 3,231. Un prompt y dos posiciones para la comparación CPU; no prueba ausencia de errores generales. Requiere contextos largos y fallos inyectados para ampliar la validación.
- Perfil de energía COMPUTE: 236,7 tok/s contra 240,1 tok/s anterior, sin ventaja medible en cuatro semillas.
- Fusión de kernels de verify: el control de duplicación midió 0,135 ms para FFN plan y variación entre bases de 0,30 ms; no se recomienda fusionar sin una medición mejor resuelta. Reentrenamiento del borrador y meta de 400 tok/s siguen abiertos; no se presentan como alcanzados.
- Glimmer fue una rama exploratoria descartada; no se incorpora ni se redistribuyen sus pesos.

## Cuota real: resultado inconcluso

La medición mediante panel compartido de uso de 5 horas no aisló ejecuciones ni alcanzó la resolución mínima prefijada. Falló la API de uso (-32000) y no hubo ventanas/contextos independientes. El estudio no atribuye ahorros de cuota o dinero. La telemetría personal y los porcentajes de cuenta no se publican; no son necesarios para reproducir la selección.

La siguiente fase exige una A/B con el mismo modelo y esfuerzo, preguntas evaluadas sin consultar claves, contextos nuevos e independientes, registro de reintentos y overhead, y controles contra actividad simultánea o reinicios. Si cualquier consumo del bloque es inferior a 3 puntos porcentuales o los intervalos de ±1 punto se solapan, se informa resolución insuficiente. No extrapolar a programación o razonamiento general. No comprar créditos ni provocar reinicios.

## Evidencia y límites de publicación

El código probado de selección (`NEXO/compartido.py`, `NEXO/auxiliar.py`), el banco congelado, seis documentos técnicos, índices del experimento, conteo por pregunta y telemetría numérica de inferencia se incluyen. El adaptador de servidor público es local y portátil; no incorpora el lanzador privado ni el control de procesos. Se excluyen archivos de cuenta, historial privado, rutas personales, claves, pesos de terceros y logs crudos. Los resultados históricos agregados sirven de contexto; su reproducción completa requeriría los materiales originales de cada fase, no publicados por privacidad.
