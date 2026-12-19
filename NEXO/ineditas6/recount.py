"""Optional Qwen vocabulary-only recount; pass the compiled contar.cpp and GGUF."""
import json,subprocess,sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import compartido as n
import auxiliar as aux
aux.disponibilidad=lambda:""
bank=json.loads((D/"banco.json").read_text())
files=[n.ROOT/"Citron-300"/(s+".md") for s in dict.fromkeys(row[0] for row in bank)]
full=[n.completo(files) for _ in bank]
local=["Búsqueda literal · evidencia parcial\n"+n.lexical(r[3],files) for r in bank]
data={"completo":full,"local":local}
for label in ("original","swift"):
    ans=json.loads((D/(label+".json")).read_text())
    data[label]=[aux.elegir(r[3],ev,lambda p:ans[str(i)]) for i,(r,ev) in enumerate(zip(bank,local),1)]
texts=[s.encode() for group in data.values() for s in group]
encoded=b"".join(str(len(s)).encode()+b"\n"+s for s in texts)
p=subprocess.run(sys.argv[1:3],input=encoded,capture_output=True,check=True)
counts=list(map(int,p.stdout.split()))
assert len(counts)==len(texts)
for i,label in enumerate(data):
    c=sum(counts[i*12:(i+1)*12])
    print(label,c,round(100*(1-c/sum(counts[:12])),2))
