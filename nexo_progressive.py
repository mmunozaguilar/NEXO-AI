#!/usr/bin/env python3
"""Pre-cloud CPU router, optional operator-controlled local draft backends."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/"NEXO"))
from router import Memory,strict_json
from progressive import cascade,Budget,loopback_backend

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",default=".")
    p.add_argument("--allow-json",action="append",default=[])
    p.add_argument("--cache",type=Path)
    p.add_argument("--backend",action="append",default=[],metavar="STAGE=PORT:MODEL")
    p.add_argument("--confirm-exclusive",action="store_true",help="Confirm operator owns the local GPU/server reservation")
    p.add_argument("--attempts",type=int,default=2)
    p.add_argument("--output-tokens",type=int,default=1024)
    p.add_argument("--per-attempt",type=int,default=512)
    p.add_argument("--input-bytes",type=int,default=24000)
    p.add_argument("--seconds",type=float,default=90)
    p.add_argument("--feedback",type=Path,help="Explicit operator-verified feedback JSON; local only")
    a=p.parse_args()
    if a.backend and not a.confirm_exclusive:p.error("local backends require --confirm-exclusive")
    try:
        data=sys.stdin.buffer.read(64_001)
        if len(data)>64_000:raise ValueError("task too large")
        task=strict_json(data.decode())
        backends={}
        for config in a.backend:
            stage,endpoint=config.split("=",1);port,model=endpoint.split(":",1)
            if stage not in ("swift","original") or stage in backends:raise ValueError("invalid backend stage")
            backends[stage]=loopback_backend(int(port),model)
        feedback=[]
        if a.feedback:
            with a.feedback.open("rb") as f:raw=f.read(1_000_001)
            if len(raw)>1_000_000:raise ValueError("feedback too large")
            feedback=strict_json(raw.decode())
            if not isinstance(feedback,list):raise ValueError("feedback must be a list")
        memory=Memory(a.cache) if a.cache else None
        try:
            result=cascade(task,a.root,a.allow_json,memory,backends,
              budget=Budget(a.attempts,a.output_tokens,a.per_attempt,a.input_bytes,a.seconds),feedback=feedback)
        finally:
            if memory:memory.close()
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,TypeError) as exc:p.error(str(exc))
if __name__=="__main__":main()
