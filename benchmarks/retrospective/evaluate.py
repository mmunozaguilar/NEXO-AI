"""Offline retrospective routing verification; no API or GPU calls."""
import argparse,hashlib,json,sys,time
from pathlib import Path
from unittest.mock import patch
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(ROOT))
from nexo_preflight import preflight
from router import canonical

def evaluate():
    for line in (D/"frozen.sha256").read_text().splitlines():
        expected,path=line.split("  ",1)
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected,path
    bank=json.loads((D/"bank.json").read_text())
    results=[]
    start=time.perf_counter()
    cpu=time.process_time()
    with patch("socket.socket",side_effect=AssertionError("network forbidden")):
        for c in bank:
            r=preflight(c["task"],ROOT,["NEXO/ineditas6/performance.json","benchmarks/v2/results.json"])
            final=c["expected_route"]=="local"
            ok=r["route"]==c["expected_route"] and r["final"]==final
            if final:ok=ok and canonical(r["result"])==canonical(c["expected"]) and r["handoff"] is None
            else:ok=ok and r["handoff"] is not None
            results.append({"id":c["id"],"route":r["route"],"final":r["final"],"pass":ok,
                            "cloud_calls":r["cloud_calls"],"model_calls":r["model_calls"]})
    counts={"cases":len(bank),"passed":sum(r["pass"] for r in results),
            "exact_local":sum(r["final"] and r["pass"] for r in results),
            "review":sum(not r["final"] for r in results),
            "false_final":sum(r["final"] and not r["pass"] for r in results),
            "cloud_calls":sum(r["cloud_calls"] for r in results),"model_calls":sum(r["model_calls"] for r in results)}
    return {**counts,"wall_ms":round((time.perf_counter()-start)*1000,3),
            "cpu_ms":round((time.process_time()-cpu)*1000,3),"details":results}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");a=p.parse_args()
    r=evaluate()
    print(json.dumps({k:v for k,v in r.items() if k!="details"}))
    assert r["cases"]==r["passed"]==100 and r["exact_local"]==80 and r["review"]==20 and r["false_final"]==r["cloud_calls"]==r["model_calls"]==0
    if not a.check:(D/"results.json").write_text(json.dumps(r,indent=2)+"\n")
