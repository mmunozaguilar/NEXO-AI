"""Conservative CPU → local candidates → operator review; no cloud execution."""
import json,re,time,http.client
from dataclasses import dataclass
from decimal import Decimal
from collections import defaultdict
from fractions import Fraction
from router import route,number,canonical,EXPRESSION,OPS

N=r"([+-]?\d{1,40}(?:\.\d{1,40})?)"
GRAMMARS=[
 (rf"(?:suma|sumar)\s+{N}\s+y\s+{N}","add",False),
 (rf"add\s+{N}\s+and\s+{N}","add",False),
 (rf"(?:multiplica|multiplicar)\s+{N}\s+por\s+{N}","mul",False),
 (rf"multiply\s+{N}\s+by\s+{N}","mul",False),
 (rf"(?:resta|restar)\s+{N}\s+a\s+{N}","sub",True),
 (rf"subtract\s+{N}\s+from\s+{N}","sub",True),
 (rf"(?:divide|dividir)\s+{N}\s+entre\s+{N}","div",False),
 (rf"divide\s+{N}\s+by\s+{N}","div",False)
]

def normalize(task):
    """Equivalence is proven by typed intent, never fuzzy similarity or model guessing."""
    if not isinstance(task,dict):return task
    t=task
    if set(t)=={"type","text"} and t["type"]=="request" and isinstance(t["text"],str):
        text=t["text"].strip()
        m=EXPRESSION.fullmatch(text)
        if m:t={"type":"arithmetic","op":OPS[m[2]],"values":[m[1],m[3]]}
        else:
            for pattern,op,reverse in GRAMMARS:
                m=re.fullmatch(pattern,text,re.I)
                if m:
                    pair=list(m.groups())
                    t={"type":"arithmetic","op":op,"values":pair[::-1] if reverse else pair}
                    break
    if set(t)=={"type","op","values"} and t["type"]=="arithmetic" and isinstance(t["values"],list) and len(t["values"])==2:
        try:
            items=[]
            for raw in t["values"]:
                f=number(raw)
                # Format exact input decimals without trailing zeros, no precision rounding.
                dec=format(Decimal(raw),"f")
                if "." in dec:dec=dec.rstrip("0").rstrip(".")
                if not f:dec="0"
                items.append((f,dec))
            if t["op"] in ("add","mul"):items.sort(key=lambda x:x[0])
            return {"type":"arithmetic","op":t["op"],"values":[x[1] for x in items]}
        except (ValueError,TypeError):pass
    return t

@dataclass(frozen=True)
class Budget:
    attempts:int=2
    output_tokens:int=1024
    per_attempt_tokens:int=512
    input_bytes:int=24000
    wall_seconds:float=90
    def __post_init__(self):
        if (type(self.attempts) is not int or not 0<=self.attempts<=2 or
            type(self.output_tokens) is not int or not 0<=self.output_tokens<=8192 or
            type(self.per_attempt_tokens) is not int or not 1<=self.per_attempt_tokens<=4096 or
            type(self.input_bytes) is not int or not 1<=self.input_bytes<=64000 or
            not 0<self.wall_seconds<=300):raise ValueError("invalid budget")

def skip_models(records,kind):
    """Only independent explicit verification counts. Never relax acceptance."""
    counts=defaultdict(lambda:[0,0]);seen=set()
    for row in records:
        if not isinstance(row,dict) or row.get("kind")!=kind or row.get("verified") is not True or type(row.get("passed")) is not bool:
            continue
        stage=row.get("stage");case=row.get("case_id")
        if stage not in ("swift","original") or not isinstance(case,str) or not case or (stage,case) in seen:continue
        seen.add((stage,case));counts[stage][0]+=1;counts[stage][1]+=not row["passed"]
    # Skip a failing stage, NOT the verifier. Feedback can only escalate.
    return {stage for stage,(n,fail) in counts.items() if n>=20 and fail/n>=.30}

def cascade(task,root=".",allowed=(),memory=None,backends=None,verify=None,budget=Budget(),feedback=()):
    start=time.monotonic()
    first=route(normalize(task),root,allowed,memory)
    out={"route":first["route"],"final":first["final"],"cpu":first,"attempts":[],
         "cloud_calls":0,"model_calls":0,"reserved_output_tokens":0,"reported_output_tokens":0,
         "unknown_output_usage":0,"reported_input_tokens":0,"next_action":None}
    if first["final"]:
        out["result"]=first["result"];return out
    if first["route"]!="local_model_candidate":
        out["next_action"]="operator review; paid service only by explicit external action"
        return out
    kind=task["op"]
    skip=skip_models(feedback,kind)
    out["skipped_by_feedback"]=sorted(skip)
    prompt=f"Create a provisional {kind} draft for the input. Do not certify correctness.\n"+task["text"]
    size=len(prompt.encode())
    stages=[s for s in ("swift","original") if s not in skip]
    if not backends:
        out["next_action"]="operator may run "+", then ".join(stages) if stages else "operator review"
        return out
    used_input=0
    for stage in stages:
        if stage not in backends:continue
        cap=min(budget.per_attempt_tokens,budget.output_tokens-out["reserved_output_tokens"])
        remaining=budget.wall_seconds-(time.monotonic()-start)
        if out["model_calls"]>=budget.attempts or cap<1 or used_input+size>budget.input_bytes or remaining<=0:break
        out["model_calls"]+=1;out["reserved_output_tokens"]+=cap;used_input+=size
        entry={"stage":stage,"input_bytes":size,"reserved_output_tokens":cap,"status":"error"}
        try:
            result=backends[stage](prompt,cap,remaining)
            text=result["text"]
            if not isinstance(text,str) or not text.strip():raise ValueError("empty response")
            for k,target in (("completion_tokens","reported_output_tokens"),("prompt_tokens","reported_input_tokens")):
                n=result.get(k)
                if type(n) is int and n>=0:out[target]+=n
                elif k=="completion_tokens":out["unknown_output_usage"]+=1
            if result.get("incomplete") or (type(result.get("completion_tokens")) is int and result["completion_tokens"]>cap):
                entry["status"]="incomplete_or_over_budget"
            elif verify is None:
                entry["status"]="unverified_candidate";out["candidate"]=text
                out["route"]="local_model_candidate";out["next_action"]="independent verification required"
                out["attempts"].append(entry);return out
            elif verify(task,text) is True:
                entry["status"]="verified";out["attempts"].append(entry)
                out.update(route=stage,final=True,result=text);return out
            else:entry["status"]="rejected"
        except Exception as e:
            entry["error_type"]=type(e).__name__
            out["unknown_output_usage"]+=1
        out["attempts"].append(entry)
    out["route"]="review"
    out["next_action"]="operator review; no automatic paid request"
    return out

def loopback_backend(port,model):
    """Explicit operator-configured local server; never starts/switches a model."""
    if type(port) is not int or not 1<=port<=65535 or not isinstance(model,str) or not model:raise ValueError("local endpoint")
    def request(path,body,timeout):
        c=http.client.HTTPConnection("127.0.0.1",port,timeout=timeout)
        try:
            c.request("POST" if body else "GET","/v1/"+path,json.dumps(body) if body else None,
                      {"Content-Type":"application/json"})
            r=c.getresponse()
            if r.status!=200:raise ValueError("local status")
            return json.loads(r.read(4_000_000))
        finally:c.close()
    def call(prompt,cap,remaining):
        t=time.monotonic()
        models=request("models",None,min(4,remaining))
        if [x["id"] for x in models["data"]]!=[model]:raise ValueError("intended exclusive model not loaded")
        remaining-=time.monotonic()-t
        if remaining<=0:raise TimeoutError()
        r=request("chat/completions",{"model":model,"messages":[{"role":"user","content":prompt}],
                  "max_tokens":cap,"temperature":0,"stream":False},remaining)
        c=r["choices"][0];usage=r.get("usage") or {}
        return {"text":c["message"]["content"],"incomplete":c.get("finish_reason")!="stop",
                "completion_tokens":usage.get("completion_tokens"),"prompt_tokens":usage.get("prompt_tokens")}
    return call
