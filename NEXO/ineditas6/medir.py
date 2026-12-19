"""Mida una sola variante con Citron ya cargado por su propietario.
No enciende ni apaga GPU; requiere reserva exclusiva del propietario."""
import json,sys,subprocess,time
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import citron
label=sys.argv[1]
assert label in ('original','swift')
model=citron.request('models')['data'][0]
assert ('swift' in model['id'].lower())==(label=='swift'), 'Load the requested model first'
prompts=json.loads(subprocess.run([sys.executable,'-I',str(D/'validar.py'),'prompts','.'],cwd=D,capture_output=True,text=True,check=True).stdout)
a,meta={},[]
t0=time.monotonic()
for i,p in prompts.items():
    t=time.monotonic()
    raw=None
    try:
        raw=citron.ask(p)
        parts=len(json.loads(p[p.index('{'):])['fragmentos'])
        ids=json.loads(raw)
        valid=isinstance(ids,list) and bool(ids) and all(type(j)==int and 0<=j<parts for j in ids)
        meta.append({'i':i,'valid_indices':valid,'seconds':round(time.monotonic()-t,3)})
        a[i]=raw
    except (OSError,ValueError,KeyError,TypeError) as e:
        meta.append({'i':i,'error':str(e),'seconds':round(time.monotonic()-t,3)})
        a[i]=raw if raw is not None else '[]'
    (D/(label+'.json')).write_text(json.dumps(a,ensure_ascii=False))
(D/(label+'.meta.json')).write_text(json.dumps({'model':model['id'],'calls':meta,'wall_s':time.monotonic()-t0},indent=2))
subprocess.run([sys.executable,'-I',str(D/'validar.py'),'auto','.'],cwd=D,env=dict(__import__('os').environ,INDICES=label+'.json'),check=True)
