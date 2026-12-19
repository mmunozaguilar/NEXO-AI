"""Retrospective workload derived from measured public NEXO research artifacts."""
import json,hashlib,random
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
perf="NEXO/ineditas6/performance.json";v2="benchmarks/v2/results.json"
p=json.loads((ROOT/perf).read_text(),parse_float=Decimal)
m=json.loads((ROOT/v2).read_text())
cases=[]
def lookup(question,file,path,expected):
    cases.append(dict(question=question,task={"type":"json_lookup","file":file,"path":path},expected_route="local",expected=expected))
def diff(question,a,b):
    cases.append(dict(question=question,task={"type":"arithmetic","op":"sub","values":[str(a),str(b)]},
                      expected_route="local",expected=str(Fraction(a)-Fraction(b))))
for model in ("original","swift"):
    assert len(p[model])==11
    for i,r in enumerate(p[model]):
        for key in ("prefill_tokens","decode_tokens"):
            lookup(f"{model}, llamada {i+1}: {key}",perf,[model,i,key],r[key])
for i,(a,b) in enumerate(zip(p["original"],p["swift"])):
    diff(f"Llamada {i+1}, tokens decode Original menos Swift",a["decode_tokens"],b["decode_tokens"])
    diff(f"Llamada {i+1}, tok/s decode Swift menos Original",b["decode_tps"],a["decode_tps"])
for method in ("full","legacy","bm25","tfidf","adaptive"):
    for key in ("correct","tokens"):
        lookup(f"Banco v2: {method} {key}",v2,["methods",method,key],m["methods"][method][key])
for key in ("explicit_source","full_uncertain_scope","full_ambiguous_comparison"):
    lookup("Banco v2, número de rutas "+key,v2,["adaptive_routes",key],m["adaptive_routes"][key])
diff("Banco v2: tokens completos menos adaptativo",m["methods"]["full"]["tokens"],m["methods"]["adaptive"]["tokens"])
assert len(cases)==80
# Paraphrases of actual unresolved research questions in the published roadmap.
for q in [
"Determinar el ahorro real en la cuota de cinco horas de ChatGPT mediante grupos independientes.",
"Determinar si el ahorro de contexto prolonga nuestra cuota semanal de ChatGPT.",
"Verificar el ahorro de cuota real en Claude con el mismo trabajo.",
"Verificar el ahorro de cuota real en Gemini con tareas equivalentes.",
"Validar calidad de respuestas generadas con Qwen original en 100 casos.",
"Validar calidad de respuestas generadas con Swift en 100 casos.",
"Comparar recuperación semántica BGE-M3 contra NEXO con un modelo real.",
"Determinar portabilidad de kernels Citron en otra GPU AMD.",
"Validar Citron y DFlash2 en una GPU NVIDIA.",
"Medir costo eléctrico incremental de inferencia local.",
"Reentrenar el borrador DFlash2 manteniendo calidad de programación.",
"Validar si el modelo reentrenado llega a 400 tok/s reales.",
"Auditar divergencias numéricas de verify con contexto largo.",
"Probar pérdida de calidad al inyectar un fallo en verificación DFlash2.",
"Determinar si el perfil COMPUTE mejora consumo energético real.",
"Comparar calidad de programación compleja Original frente a Swift con nuevos tests.",
"Evaluar memoria semántica fuera de equivalencias aritméticas.",
"Validar interoperabilidad MCP con clientes reales.",
"Integrar deltas con un receptor que conserve la base y medir tokens facturados.",
"Analizar factura real con costos por tarea y correcciones."
]:
    cases.append(dict(question=q,task={"type":"request","text":q},expected_route="review"))
random.Random(20261219).shuffle(cases)
for i,c in enumerate(cases,1):c["id"]=i
(D/"bank.json").write_text(json.dumps(cases,ensure_ascii=False,indent=2)+"\n")
paths=[D/"bank.json",ROOT/perf,ROOT/v2]
(D/"frozen.sha256").write_text("".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(ROOT)}\n" for f in paths))
