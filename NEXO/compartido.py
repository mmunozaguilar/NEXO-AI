"""Recuperación local de evidencia para Astra, Claude y Gemini."""
import argparse, re, sys, hashlib, json, sqlite3, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import nexo

def mesa(ids,tema):
    rows=[r for r in nexo.read() if not tema or r[2]==tema]
    if not ids:
        return nexo.index(rows[-12:])
    found=[r for r in rows if r[0] in ids]
    if set(ids)-{r[0] for r in found}: raise ValueError('Faltan ID solicitados')
    return nexo.pack(found)

def numeros(text):
    """Cardinales españoles hasta 999999 como pistas adicionales."""
    small=dict(zip('cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve'.split(),range(30)))
    small.update(un=1,una=1,cien=100,ciento=100)
    small.update(zip('treinta cuarenta cincuenta sesenta setenta ochenta noventa'.split(),range(30,100,10)))
    small.update(zip('doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos'.split(),range(200,1000,100)))
    small.update({w[:-2]+"as":v for w,v in small.items() if w.endswith("ientos")})
    tokens=re.findall(r'\w+|[^\w\s]',text.lower())
    total=part=0
    for i,t in enumerate(tokens+['.']):
        if t=='mil' and not total:
            total=(part or 1)*1000
            part=0
        elif t in small:
            part+=small[t]
        elif t=='y' and part%100 in range(30,100,10) and 0<small.get(tokens[i+1] if i+1<len(tokens) else '',0)<10:
            continue
        else:
            if total+part>=2: yield str(total+part)
            total=part=0

def pistas(q):
    aliases={'dispers':'sparse','dens':'dense','cabeza':'head','consulta':'query',
             'clave':'key','lectura':'read','escritura':'write','entrada':'input',
             'salida':'output','borrador':'draft','verific':'verify','capas':'layers'}
    words=re.findall(r'\w+',q.lower())
    return {v for k,v in aliases.items() if any(w.startswith(k) for w in words)}

def lexical(q,files):
    terms=set(re.findall(r'[\w.-]{3,}',q.lower()))-set('para con del una por los las que qué cómo cuál'.split())
    terms.difference_update('ese esta sobre como deben primero segundo tiene dónde según dos tres cuál cuáles'.split())
    # Formas irregulares de revertir, frecuentes en instrucciones de reversión.
    terms={'rever' if t.startswith('reviert') else t for t in terms}
    anchors=set(re.findall(r'\b(?:[a-z]+\d+|\d+(?:\.\d+)+|\w+_\w+)\b',q.lower()))
    nums=set(numeros(q))|set(re.findall(r'\b[0-9]{2,}\b',q))
    compare=re.search(r'\b(vs|entre|frente|compar\w*|variante\w*|diferencia\w*)\b',q.lower())
    synonyms=pistas(q) if compare else set()
    terms.update(synonyms)
    # Siglas y nombres técnicos distintivos. Limitar el peso de números aislados.
    terms.update(re.findall(r'\b[A-Z][A-Z0-9]\b',q))
    terms={t.lower().strip('.') for t in terms if t.strip('.')}
    words=set(re.findall(r'\w+',q.lower()))
    stems={f:set(re.findall(r'\w+',f.stem.lower())) for f in files}
    hits=[]
    for f in files:
        unique={w for w in words & stems[f] if len(w)>1 and sum(w in v for v in stems.values())==1}
        bonus=12*len(unique)
        lines=f.read_text(errors='replace').splitlines()
        for i,line in enumerate(lines):
            exact=sum(k in line.lower() for k in anchors)
            exact+=len(nums.intersection(re.findall(r'\d+',line)))
            if not exact and not (bonus and i==0) and not any(t in line.lower() for t in terms): continue
            nearby=' '.join(lines[max(0,i-3):i+7]).lower()
            score=sum((2 if t in nearby else 0)+5*(t in line.lower()) for t in terms-unique)
            score+=sum(4 for t in synonyms if t in line.lower())
            if compare:
                score+=sum(3 for t in anchors|synonyms if t in nearby)
            score+=bonus + min(exact,2)*2 + 2*sum(t in f.stem.lower() for t in terms if len(t)>3)
            if '|' in line and 'tabla' in q.lower() and any(t in line.lower() for t in anchors):
                score+=30
            if line.startswith('#'):
                score+=sum(3 for t in terms if len(t)>3 and t in line.lower())
            if bonus and i==0: score+=6
            if score: hits.append((score,f,i,lines))
    out=[]; seen=[]
    for _,f,i,lines in sorted(hits,key=lambda x:-x[0]):
        if any(f==p and a<=i<b for p,j,a,b in seen): continue
        heading=lines[i].startswith('#')
        start=i if heading else max(0,i-3)
        if start<5 and not heading and not nums: start=0
        end=i+11
        if heading and i<5: start=0
        if heading and i>0:
            end=next((j for j in range(i+1,min(len(lines),i+30)) if lines[j].startswith('# ' ) or lines[j].startswith('##')),i+30)
        if start==0: end=max(end,14)
        if any(f==p and a==start for p,_,a,_ in seen): continue
        out.append(f'=== {f.relative_to(ROOT)}:{start+1} ===\n'+'\n'.join(lines[start:end])[:1800])
        seen.append((f,i,start,start+out[-1].count("\n")))
        if len(out)==3: break
    return '\n'.join(out) or 'Sin coincidencias literales. Amplíe la búsqueda.'

def completo(files):
    return 'Contexto completo\n'+'\n'.join(
        f'=== {f.relative_to(ROOT)}:1 ===\n'+f.read_text(errors='replace') for f in files)

def directo(q,files):
    # Exigir identificadores técnicos presentes y raros, sin excluir fuentes.
    keys=set(re.findall(r'\b\w+_\w+\b',q.lower()))
    if not keys or len(files)>1: return None
    f=files[0]
    lines=f.read_text(errors='replace').splitlines()
    found={k:[i for i,line in enumerate(lines) if k in line.lower()] for k in keys}
    if not all(found.values()): return None
    hits=sorted(set(i for group in found.values() for i in group))
    if len(hits)>4: return None
    spans=[]
    for i in hits:
        start=max(0,i-4)
        if spans and start<=spans[-1][1]: spans[-1][1]=i+11
        else: spans.append([start,i+11])
    text='\n'.join(f'=== {f.relative_to(ROOT)}:{a+1} ===\n'+'\n'.join(lines[a:b]) for a,b in spans)
    if len(text)<=4800: return 'Búsqueda directa · evidencia parcial\n'+text

def docs(q,paths,literal=False,full=False):
    files=[(ROOT/p).resolve() for p in paths]
    if not q.strip() or not files or len(files)>60: raise ValueError('Revise pregunta o cantidad de archivos')
    for f in files:
        if not f.is_relative_to(ROOT) or any(x.startswith('.') for x in f.relative_to(ROOT).parts) or f.suffix not in {'.md','.txt','.py','.rb','.log','.csv'} or not f.is_file():
            raise ValueError('Use archivos de texto del proyecto')
    size=sum(f.stat().st_size for f in files)
    if size>4000000: raise ValueError('Máximo 4 MB')
    if full or (not literal and size<=4096): return completo(files)
    if literal: return 'Búsqueda literal · evidencia parcial\n'+lexical(q,files)
    # Caché local acotada de evidencia. No persiste preguntas ni respuestas de Qwen.
    key=hashlib.sha256(json.dumps([q,str(ROOT),[(str(f),hashlib.sha256(f.read_bytes()).hexdigest())
        for f in [Path(__file__),*files]]],ensure_ascii=False).encode()).hexdigest()
    try:
        cache=HERE/'.cache-nexo'
        cache.mkdir(mode=0o700,exist_ok=True)
        db=sqlite3.connect(cache/'evidencia.db',timeout=.3)
    except (OSError,sqlite3.Error): return seleccionar(q,files,size)
    result=None
    try:
        db.execute('CREATE TABLE IF NOT EXISTS fragmentos (clave TEXT PRIMARY KEY, fecha INTEGER, texto TEXT)')
        row=db.execute('SELECT texto FROM fragmentos WHERE clave=? AND fecha>?',(key,time.time()-86400)).fetchone()
        if row: return row[0]
        result=seleccionar(q,files,size)
        if result.startswith(('Búsqueda directa','Selector híbrido')) and len(result)<12000:
            with db:
                db.execute('INSERT OR REPLACE INTO fragmentos VALUES(?,?,?)',(key,time.time(),result))
                db.execute('DELETE FROM fragmentos WHERE fecha<? OR clave NOT IN (SELECT clave FROM fragmentos ORDER BY fecha DESC LIMIT 64)',(time.time()-86400,))
        return result
    except sqlite3.Error: return result or seleccionar(q,files,size)
    finally: db.close()

def seleccionar(q,files,size):
    answer=directo(q,files)
    if answer: return answer
    if all(f.suffix!='.log' for f in files):
        sys.path.insert(0,str(ROOT/'Citron-300/selector/s12-largo'))
        try:
            from selector_mcp import buscar
            result=buscar(q,list(map(str,files)))
            if result and result.strip():
                if len(result.encode())>=size: return completo(files)
                return 'Selector híbrido · evidencia parcial\n'+result
        except Exception as exc:
            print('Selector no disponible:',type(exc).__name__,file=sys.stderr)
    result=lexical(q,files)
    if (len(result.encode())>=size or
            (result.startswith('Sin coincidencias') and size<=16000)):
        return completo(files)
    return 'Búsqueda literal · evidencia parcial\n'+result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='op',required=True)
    m=sub.add_parser('mesa'); m.add_argument('ids',type=int,nargs='*'); m.add_argument('--tema')
    d=sub.add_parser('docs'); d.add_argument('pregunta'); d.add_argument('archivos',nargs='+'); modes=d.add_mutually_exclusive_group()
    modes.add_argument('--literal',action='store_true')
    modes.add_argument('--completo',action='store_true')
    modes.add_argument('--sin-qwen',action='store_true')
    sub.add_parser('cron').add_argument('archivos',nargs='+')
    a=parser.parse_args()
    try:
        if a.op=='mesa': print(mesa(a.ids,a.tema))
        elif a.op=='cron':
            from auxiliar import cron
            print(cron(a.archivos))
        else:
            result=docs(a.pregunta,a.archivos,a.literal,a.completo)
            if not (a.literal or a.completo or a.sin_qwen):
                from auxiliar import elegir
                result=elegir(a.pregunta,result)
            print(result)
    except (OSError,ValueError) as e: parser.error(str(e))
