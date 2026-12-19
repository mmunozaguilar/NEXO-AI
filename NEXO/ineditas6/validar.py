import sys,json,re,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent)]
import auxiliar as aux, compartido as n
if sys.argv[1]=='antes': import antes as n
n.ROOT=D.parents[1]
# Solo reproducción de índices. Nunca llamar al servidor desde el evaluador.
aux.disponibilidad=lambda:''
bank=json.loads((D/sys.argv[2]/'banco.json').read_text())
files=[n.ROOT/'Citron-300'/(s+'.md') for s in dict.fromkeys(row[0] for row in bank)]
mode=sys.argv[1]
if mode in ('auto','qwen'): answers=json.loads((D/__import__('os').environ.get('INDICES','indices.json')).read_text())
total=score=calls=0
prompts={}
for i,(s,a,b,q,keys) in enumerate(bank,1):
    src=(n.ROOT/'Citron-300'/(s+'.md')).read_text().splitlines()
    assert all(k in '\n'.join(src[a-1:b]) for k in keys),i
    ev='Búsqueda literal · evidencia parcial\n'+n.lexical(q,files)
    parts=re.split(r'(?m)(?=^=== .+:\d+ ===$)',ev)[1:]
    if mode=='prompts':
        aux.elegir(q,ev,lambda p: prompts.setdefault(i,p) and "[]")
        continue
    if mode=='normal': ev=n.docs(q,[str(f) for f in files])
    if mode=='full':r=n.completo(files)
    elif mode in ('local','antes','normal'):r=ev
    elif mode=='auto':
        def replay(p):
            global calls
            calls+=1
            return answers[str(i)]
        r=aux.elegir(q,ev,replay)
    elif mode=='qwen':
        calls+=1
        ids=json.loads(answers[str(i)])
        assert all(type(j)==int and 0<=j<len(parts) for j in ids)
        r='\n'.join(parts[j] for j in sorted(set(ids))) if ids else ev
    found=[]
    for block in re.split(r'(?m)(?=^=== .+:\d+ ===$)',r):
        m=re.match('=== Citron-300/'+re.escape(s)+r'\.md:(\d+) ===\n',block)
        if m:
            for j,line in enumerate(block[m.end():].splitlines(),int(m[1])):
                if a<=j<=b and src[j-1].startswith(line):found.append(line)
    missing=[k for k in keys if k not in '\n'.join(found)]
    score+=not missing
    total+=len(r.encode())
    print(i,len(r.encode()),missing)
if prompts:print(json.dumps(prompts))
else:print(mode,score,total,calls)
