#!/usr/bin/env python3
"""Run a local task or batch before asking a paid assistant; no remote calls."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/"NEXO"))
from router import route,Memory,strict_json,MAX_TASK
from economics import summarize,compare_metered

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",default=".")
    p.add_argument("--allow-json",action="append",default=[])
    p.add_argument("--cache",type=Path,help="Opt-in private SQLite memory; may store result values")
    p.add_argument("--batch",action="store_true")
    p.add_argument("--compare-metered",action="store_true",help="Read caller-provided baseline/routed actual charge exports")
    a=p.parse_args()
    try:
        data=sys.stdin.buffer.read(4_000_001)
        if len(data)>4_000_000:raise ValueError("input too large")
        obj=strict_json(data.decode("utf-8"))
        if a.compare_metered:
            print(json.dumps(compare_metered(obj["baseline"],obj["routed"]),ensure_ascii=False,indent=2));return
        if a.batch and (not isinstance(obj,list) or len(obj)>1000):raise ValueError("batch must be at most 1000 tasks")
        mem=Memory(a.cache) if a.cache else None
        try:
            if a.batch:
                results=[route(t,a.root,a.allow_json,mem) for t in obj]
                result={"results":results,"summary":summarize(results)}
            else:result=route(obj,a.root,a.allow_json,mem)
        finally:
            if mem:mem.close()
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,TypeError,KeyError) as exc:p.error(str(exc))

if __name__=="__main__":main()
