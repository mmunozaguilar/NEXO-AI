"""Replay deterministic retrieval baselines on the frozen 100-question bank."""
import argparse,collections,csv,hashlib,json,re,subprocess,sys,time
from pathlib import Path
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(ROOT/"NEXO"))
import adaptive
import compartido as core
core.ROOT=ROOT

def evidence_found(text,required):
    for match in re.finditer(r"(?m)^=== (.+):(\d+) ===\n",text):
        if match[1]!=required["file"]:
            continue
        body=re.split(r"(?m)^=== .+:\d+ ===\n",text[match.end():],maxsplit=1)[0].splitlines()
        offset=required["line"]-int(match[2])
        if 0<=offset<len(body) and body[offset]==required["text"]:
            return True
    return False

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--counter",nargs=2,metavar=("EXECUTABLE","GGUF"))
    ap.add_argument("--check",action="store_true",help="Check published coverage/bytes without replacing recorded results")
    args=ap.parse_args()
    for line in (D/"frozen.sha256").read_text().splitlines():
        h,path=line.split("  ",1)
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==h,path
    bank=json.loads((D/"bank.json").read_text())
    paths=[str(p.relative_to(ROOT)) for p in sorted((D/"corpus").glob("*.md"))+sorted((ROOT/"Citron-300").glob("*.md"))]
    files=adaptive.resolve_files(ROOT,paths)
    rows=[]; texts=[]; summary={}; routes=collections.Counter()
    for r in bank:
        for item in r["required"]:
            assert (ROOT/item["file"]).read_text().splitlines()[item["line"]-1]==item["text"]
        for method in ("full","legacy","bm25","tfidf","adaptive"):
            start=time.perf_counter()
            if method=="full": text=adaptive.complete(ROOT,files); route="full"
            elif method=="legacy": text="Búsqueda literal · evidencia parcial\n"+core.lexical(r["question"],files); route="legacy"
            elif method=="adaptive":
                s=adaptive.select(r["question"],ROOT,paths)
                text,route=s.text,s.route; routes[route]+=1
            else: text=adaptive.lexical_baseline(r["question"],ROOT,paths,method); route=method
            ms=(time.perf_counter()-start)*1000
            missing=[f'{e["file"]}:{e["line"]}' for e in r["required"] if not evidence_found(text,e)]
            rows.append(dict(id=r["id"],category=r["category"],method=method,route=route,
                             passed=int(not missing),missing=";".join(missing),bytes=len(text.encode()),ms=round(ms,3)))
            texts.append(text.encode())
    if args.counter:
        payload=b"".join(str(len(x)).encode()+b"\n"+x for x in texts)
        p=subprocess.run(args.counter,input=payload,capture_output=True,check=True)
        counts=list(map(int,p.stdout.split())); assert len(counts)==len(rows)
        for row,tokens in zip(rows,counts): row["tokens"]=tokens
    for method in ("full","legacy","bm25","tfidf","adaptive"):
        r=[x for x in rows if x["method"]==method]
        s=dict(correct=sum(x["passed"] for x in r),total=len(r),bytes=sum(x["bytes"] for x in r),
               timing_ms=round(sum(x["ms"] for x in r),3),
               categories={c:sum(x["passed"] for x in r if x["category"]==c) for c in ("direct","multi","cross")})
        if args.counter: s["tokens"]=sum(x["tokens"] for x in r)
        summary[method]=s
    baseline=summary["full"]
    for s in summary.values():
        s["byte_reduction_pct"]=round(100*(1-s["bytes"]/baseline["bytes"]),2)
        if args.counter:s["token_reduction_pct"]=round(100*(1-s["tokens"]/baseline["tokens"]),2)
    if args.check:
        recorded=json.loads((D/"results.json").read_text())
        for method,metrics in summary.items():
            for field in ("correct","total","bytes","categories"):
                assert metrics[field]==recorded["methods"][method][field], (method,field)
        assert dict(routes)==recorded["adaptive_routes"]
        print("Frozen 100-question benchmark reproduced: coverage and bytes")
        return
    with (D/"results.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n'); w.writeheader(); w.writerows(rows)
    report=dict(methods=summary,adaptive_routes=dict(routes),tokenizer="original IQ2_S GGUF, no special tokens" if args.counter else None)
    (D/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__":main()
