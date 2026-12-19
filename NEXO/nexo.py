"""NEXO 0.1 · adaptador local de lectura."""
import argparse, json, sqlite3
from pathlib import Path

DB = Path.home()/'.local/share/mesa-redonda/board.db'
WORDS = ['~/.local/share/nexo/', '/path/to/project/',
         'diagnostico-rdna4/', 'lib/citron/', 'Qwen4-35B-A3B', 'citron-rdna4']
def read(db=DB):
    con=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        return con.execute('SELECT id,created_at,topic,author,message,refs FROM messages ORDER BY id').fetchall()
    finally:
        con.close()

def pack(rows, dictionary=False):
    words=WORDS if dictionary else []
    def encode(s):
        if words and s is not None:
            s=s.replace('§','§§')
            for i,w in enumerate(words):
                s=s.replace(w,'§'+str(i))
        return s
    topics=list(dict.fromkeys(x[2] for x in rows))
    dates=list(dict.fromkeys(x[1][:10] for x in rows))
    zones=list(dict.fromkeys(x[1][19:] for x in rows))
    lines=[json.dumps(['NEXO1','id DT HHMMSS autor líneas [refs] | D=día T=tema base 0, zona única. JSON alternativo [id,fecha,tema,autor,refs,líneas]',words,dates,zones,topics],ensure_ascii=False)]
    for i,t,k,a,m,r in rows:
        if len(t)>=19 and t[10]=='T' and zones==[t[19:]] and len(topics)<=10 and len(dates)<=10 and a and not any(c.isspace() for c in a) and not any(c.isspace() for c in t):
            header=f'{i} {dates.index(t[:10])}{topics.index(k)} {t[11:19].replace(":","")} {a} {m.count(chr(10))+1}'
            if len(t[11:19].replace(':',''))!=6 or t[13]!=':' or t[16]!=':': raise ValueError(t)
            lines.append(header if r is None else header+' '+json.dumps(encode(r),ensure_ascii=False))
        else:
            lines.append(json.dumps([i,t,k,a,encode(r),m.count('\n')+1],ensure_ascii=False,separators=(',',':')))
        lines.append(encode(m))
    return '\n'.join(lines)

def unpack(data):
    it=iter(data.split('\n'))
    version,_,words,dates,zones,topics=json.loads(next(it))
    if version!='NEXO1': raise ValueError(version)
    def decode(s):
        if not words or s is None: return s
        out=[]
        chars=iter(s)
        for c in chars:
            if c=='§':
                x=next(chars)
                c='§' if x=='§' else words[int(x)]
            out.append(c)
        return ''.join(out)
    rows=[]
    for line in it:
        if line.startswith('['):
            i,t,k,a,r,n=json.loads(line)
        else:
            i,dk,h,a,n,*ref=line.split(' ',5)
            i,n=int(i),int(n)
            t=dates[int(dk[0])]+'T'+h[:2]+':'+h[2:4]+':'+h[4:]+zones[0]
            k=topics[int(dk[1])]
            r=json.loads(ref[0]) if ref else None
        if type(n)!=int or n<1: raise ValueError('longitud')
        body=[]
        for _ in range(n): body.append(next(it))
        rows.append((i,t,k,a,decode('\n'.join(body)),decode(r)))
    return rows

def index(rows):
    lines=['ID tema autor | extracto parcial, recupere el original por ID']
    for i,t,k,a,m,r in rows:
        lines.append(f'{i} {k} {a} | {" ".join(m.split())[:110]}')
    return '\n'.join(lines)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',type=Path,default=DB)
    p.add_argument('--desde',type=int,default=0,help='último ID ya recibido, exclusivo')
    p.add_argument('--tema')
    p.add_argument('--ids',type=int,nargs='+')
    p.add_argument('--modo',choices=['indice','texto','diccionario'],default='indice')
    args=p.parse_args()
    selected=[x for x in read(args.db) if x[0]>args.desde and
              (not args.tema or args.tema==x[2]) and (not args.ids or x[0] in args.ids)]
    if args.ids and set(args.ids)-{x[0] for x in selected}: p.error('Faltan ID solicitados')
    print(index(selected) if args.modo=='indice' else pack(selected,args.modo=='diccionario'),end='')
