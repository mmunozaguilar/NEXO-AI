"""Frozen synthetic router contract cases; expected values authored before implementation."""
import hashlib,json,random
from pathlib import Path
D=Path(__file__).resolve().parent
fixture={"warehouse":{"capacity":2400,"reserve":160,"open":True,"regions":["north","south","west"]},
         "release":{"tag":"v2.7","rollback_minutes":10,"owner":None},
         "limits":{"retry":[2,7,19,43],"notice":"read-only","enabled":False}}
(D/"fixtures/inventory.json").write_text(json.dumps(fixture,indent=2)+"\n")
rows=[]
def add(task,result=None,route="local"):
    rows.append({"task":task,"expected_route":route,**({"expected_result":result} if route=="local" else {})})
for op,a,b,r in [
 ("add","17","25","42"),("add","-3.5","4.25","3/4"),("add","0.1","0.2","3/10"),
 ("sub","96","17","79"),("sub","1.3","2.1","-4/5"),("sub","0","0","0"),
 ("mul","12","13","156"),("mul","-8","0.125","-1"),("mul","0.05","0.6","3/100"),
 ("div","10","4","5/2"),("div","1","3","1/3"),("div","-9","6","-3/2"),
 ("percent_of","15","240","36"),("percent_of","2.5","80","2"),("percent_of","0","40","0"),
 ("percent_reduction","1000","390","61"),("percent_reduction","80","100","-25"),
 ("percent_reduction","400","400","0")]:
    add({"type":"arithmetic","op":op,"values":[a,b]},r)
add({"type":"request","text":"calcula 22 + 17"},"39")
add({"type":"request","text":"calculate -2.5 * 8"},"-20")
for op,text,needle,r in [
 ("words","uno dos tres",None,3),("words","  uno\t dos\n tres  ",None,3),("words","",None,0),
 ("words","café café té",None,3),("lines","a\nb\n",None,2),("lines","",None,0),
 ("lines","a\n\nb",None,3),("occurrences","aaaa","aa",2),("occurrences","Ana ana ANA","ana",1),
 ("occurrences","one two three","four",0)]:
    t={"type":"text_count","op":op,"text":text}
    if needle is not None:t["needle"]=needle
    add(t,r)
for path,r in [
 (["warehouse","capacity"],2400),(["warehouse","reserve"],160),(["warehouse","open"],True),
 (["warehouse","regions",2],"west"),(["release","tag"],"v2.7"),(["release","rollback_minutes"],10),
 (["release","owner"],None),(["limits","retry",3],43),(["limits","notice"],"read-only"),(["limits","enabled"],False)]:
    add({"type":"json_lookup","file":"inventory.json","path":path},r)
for task in [
 {"type":"request","text":"Revisa los riesgos de migrar una base de datos de producción."},
 {"type":"request","text":"¿Cuál es la cuota de hoy?"},
 {"type":"request","text":"Genera y ejecuta un parche del servidor."},
 {"type":"request","text":"¿Cómo debo cambiar mi tratamiento?"},
 {"type":"request","text":"calcula 2 + 3 y envía el resultado por correo"},
 {"type":"request","text":"calculate 3 ** 4"},
 {"type":"request","text":"calcula 1,5 + 2"},
 {"type":"request","text":"calcula 1 / 0"},
 {"type":"arithmetic","op":"div","values":["2","0"]},
 {"type":"arithmetic","op":"percent_reduction","values":["0","1"]},
 {"type":"arithmetic","op":"add","values":["NaN","1"]},
 {"type":"arithmetic","op":"add","values":["1e99","2"]},
 {"type":"arithmetic","op":"add","values":[True,"2"]},
 {"type":"arithmetic","op":"add","values":["1","2"],"execute":"shell"},
 {"type":"text_count","op":"occurrences","text":"abc","needle":""},
 {"type":"json_lookup","file":"../secret.json","path":["key"]},
 {"type":"json_lookup","file":"inventory.json","path":["warehouse","regions",-1]},
 {"type":"json_lookup","file":"inventory.json","path":["missing"]},
 {"type":"json_lookup","file":"inventory.json","path":["warehouse"]},
 {"type":"request","text":"Resume este documento y certifica que no omitiste riesgos."}
]:add(task,route="review")
for task in [
 {"type":"draft","op":"summarize","text":"Borrador de un manual de prueba."},
 {"type":"draft","op":"translate","text":"Translate a fictional greeting into Spanish."},
 {"type":"draft","op":"rewrite","text":"Reescribe este aviso de mantenimiento sintético."}
]:add(task,route="local_model_candidate")
assert len(rows)==63 and sum(r["expected_route"]=="local" for r in rows)==40
random.Random(191226).shuffle(rows)
for i,r in enumerate(rows,1):r["id"]=i
(D/"bank.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
files=[D/"bank.json",D/"fixtures/inventory.json"]
(D/"frozen.sha256").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(D.parents[1])}\n" for p in files))
