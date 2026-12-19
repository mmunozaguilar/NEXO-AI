"""Fail-closed deterministic task routing. Never initiates cloud/model requests."""
import hashlib,json,operator,os,re,sqlite3,stat,time
from fractions import Fraction
from pathlib import Path

VERSION="router-0.3.0"
NUMBER=re.compile(r"[+-]?(?:\d{1,40})(?:\.\d{1,40})?")
EXPRESSION=re.compile(r"(?:calcula|calculate)\s+([+-]?\d{1,40}(?:\.\d{1,40})?)\s*([+*/-])\s*([+-]?\d{1,40}(?:\.\d{1,40})?)",re.I)
OPS={"+":"add","-":"sub","*":"mul","/":"div"}
MAX_TASK=64_000
MAX_FILE=1_000_000
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(x).hexdigest()
def strict_json(s):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    def bad(x):raise ValueError("non-finite JSON")
    return json.loads(s,object_pairs_hook=pairs,parse_constant=bad)
def fields(t,required):
    if set(t)!=set(required):raise ValueError("unexpected or missing fields")
def number(x):
    if not isinstance(x,str) or not NUMBER.fullmatch(x):raise ValueError("use bounded decimal strings")
    return Fraction(x)
def scalar(x):
    if x is None or type(x) in (str,int,bool):return x
    raise ValueError("lookup supports exact JSON scalar (string, integer, boolean, null) only")

class Memory:
    """Private, opt-in bounded result cache. No prompts or unverified AI answers."""
    def __init__(self,path,ttl=86400,limit=512):
        self.path=Path(path)
        self.ttl=ttl;self.limit=limit
        if not 1<=ttl<=604800 or not 1<=limit<=4096:raise ValueError("cache limits")
        flags=os.O_CREAT|os.O_EXCL|os.O_WRONLY
        try:
            fd=os.open(self.path,flags,0o600);os.close(fd)
        except FileExistsError:pass
        st=self.path.lstat()
        if not stat.S_ISREG(st.st_mode) or (os.name=="posix" and (st.st_mode&0o077 or st.st_uid!=os.getuid())):
            raise ValueError("cache must be an owned private regular file")
        self.db=sqlite3.connect(self.path,timeout=.3)
        self.db.execute("PRAGMA trusted_schema=OFF")
        self.db.execute("CREATE TABLE IF NOT EXISTS memory(key TEXT PRIMARY KEY, result TEXT, checksum TEXT, created REAL)")
        self.db.commit()
    def close(self):self.db.close()
    def get(self,key):
        row=self.db.execute("SELECT result,checksum,created FROM memory WHERE key=?",(key,)).fetchone()
        if row and 0<=time.time()-row[2]<=self.ttl and digest(row[0].encode())==row[1]:
            return True,scalar(strict_json(row[0]))
        return False,None
    def put(self,key,result):
        value=canonical(result)
        if len(value.encode())>MAX_TASK:return
        with self.db:
            self.db.execute("DELETE FROM memory WHERE created<?",(time.time()-self.ttl,))
            self.db.execute("INSERT OR REPLACE INTO memory VALUES (?,?,?,?)",(key,value,digest(value.encode()),time.time()))
            self.db.execute("DELETE FROM memory WHERE key NOT IN (SELECT key FROM memory ORDER BY created DESC LIMIT ?)",(self.limit,))

def prepare(task,root,allowed):
    if not isinstance(task,dict) or len(canonical(task).encode())>MAX_TASK:raise ValueError("invalid task")
    typ=task.get("type")
    if typ=="request":
        fields(task,["type","text"])
        t=task["text"]
        m=EXPRESSION.fullmatch(t.strip()) if isinstance(t,str) else None
        if not m:raise ValueError("free-form or ambiguous request")
        task={"type":"arithmetic","op":OPS[m[2]],"values":[m[1],m[3]]};typ="arithmetic"
    if typ=="arithmetic":
        fields(task,["type","op","values"])
        vals=task["values"];op=task["op"]
        if not isinstance(vals,list) or len(vals)!=2:raise ValueError("two operands required")
        a,b=map(number,vals)
        funcs={"add":operator.add,"sub":operator.sub,"mul":operator.mul,"div":operator.truediv,
               "percent_of":lambda a,b:a*b/100,"percent_reduction":lambda a,b:(a-b)*100/a}
        if op not in funcs:raise ValueError("unsupported arithmetic")
        if (op=="div" and not b) or (op=="percent_reduction" and not a):raise ValueError("division by zero")
        return task,None,lambda:str(funcs[op](a,b))
    if typ=="text_count":
        op=task.get("op")
        fields(task,["type","op","text","needle"] if op=="occurrences" else ["type","op","text"])
        t=task["text"]
        if not isinstance(t,str):raise ValueError("text required")
        if op=="words":fn=lambda:len(t.split())
        elif op=="lines":fn=lambda:len(t.splitlines())
        elif op=="occurrences":
            needle=task["needle"]
            if not isinstance(needle,str) or not needle:raise ValueError("nonempty needle required")
            fn=lambda:t.count(needle)
        else:raise ValueError("unsupported count")
        return task,None,fn
    if typ=="json_lookup":
        fields(task,["type","file","path"])
        name=task["file"];path=task["path"]
        if not isinstance(name,str) or name not in allowed:raise ValueError("source not allowlisted")
        root=Path(root).resolve();f=(root/name).resolve()
        if (not f.is_relative_to(root) or f.suffix!=".json" or
            any(x.startswith(".") for x in f.relative_to(root).parts) or not f.is_file()):
            raise ValueError("invalid source")
        if not isinstance(path,list) or not 1<=len(path)<=16 or any(type(k) not in (int,str) or (type(k) is int and k<0) for k in path):
            raise ValueError("invalid lookup path")
        with f.open("rb") as stream:data=stream.read(MAX_FILE+1)
        if len(data)>MAX_FILE:raise ValueError("source too large")
        # Hash exactly the bytes read. No stale source answers after a source edit.
        source={"file":name,"sha256":digest(data)}
        def lookup():
            item=strict_json(data.decode("utf-8"))
            for k in path:
                if isinstance(item,dict) and type(k) is str:item=item[k]
                elif isinstance(item,list) and type(k) is int:item=item[k]
                else:raise ValueError("path does not match source")
            return scalar(item)
        return task,source,lookup
    raise ValueError("unsupported task type")

def route(task,root=".",allowed=(),memory=None):
    t0=time.perf_counter_ns()
    out={"route":"review","final":False,"cache_hit":False,"cloud_calls":0,"model_calls":0}
    try:
        if isinstance(task,dict) and task.get("type")=="draft":
            fields(task,["type","op","text"])
            if (task["op"] in ("summarize","translate","rewrite") and isinstance(task["text"],str)
                and 0<len(task["text"].encode())<=MAX_TASK):
                out.update(route="local_model_candidate",reason="candidate only; user/model verification required")
                return out
            raise ValueError("unsupported draft")
        normalized,source,compute=prepare(task,root,set(allowed))
        key=digest(canonical([VERSION,normalized,source]).encode())
        hit=False;result=None
        if memory:
            try:hit,result=memory.get(key)
            except (sqlite3.Error,ValueError,TypeError):pass
        if not hit:
            result=compute()
            if memory:
                try:memory.put(key,result)
                except (sqlite3.Error,ValueError,TypeError):pass
        out.update(route="local",final=True,cache_hit=hit,result=result)
        if source:out["source"]=source
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,UnicodeError,OSError,RecursionError):
        out["reason"]="unsupported, invalid or uncertain; review locally or externally"
    finally:
        out["elapsed_ms"]=round((time.perf_counter_ns()-t0)/1e6,4)
    return out
