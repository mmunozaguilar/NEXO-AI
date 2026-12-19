"""Frozen CPU equivalence and simulated cascade, no GPU or network."""
import argparse,hashlib,json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(ROOT/"NEXO"))
from router import Memory,canonical
from progressive import cascade,Budget,skip_models
from incremental import packet,apply_packet,acknowledgment,snapshot_files

def go():
    ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");args=ap.parse_args()
    for line in (D/"frozen.sha256").read_text().splitlines():
        h,p=line.split("  ",1);assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    bank=json.loads((D/"bank.json").read_text());summary={}
    with patch("socket.socket",side_effect=AssertionError("network forbidden")),tempfile.TemporaryDirectory() as tmp:
        m=Memory(Path(tmp)/"cache.sqlite")
        try:
            eq=hits=0
            for first,second,value in bank["equivalent"]:
                a=cascade({"type":"request","text":first},memory=m)
                b=cascade({"type":"request","text":second},memory=m)
                eq+=a["final"] and b["final"] and a.get("result")==b.get("result")==value
                hits+=b["cpu"]["cache_hit"]
            new=0
            for q,value in bank["distinct"]:
                r=cascade({"type":"request","text":q},memory=m)
                new+=r["final"] and r.get("result")==value and not r["cpu"]["cache_hit"]
            review=sum(not cascade({"type":"request","text":q},memory=m)["final"] for q in bank["review"])
        finally:m.close()
        assert (eq,hits,new,review)==(12,12,6,10),(eq,hits,new,review)
        summary.update(equivalent_pairs=eq,verified_cache_hits=hits,distinct_correct_no_hit=new,review_abstentions=review)
        good=0
        for _,s,o,attempts,want,calls in bank["cascade"]:
            def fake(valid):
                return lambda *_:{"text":"accepted" if valid else "wrong","completion_tokens":5,"prompt_tokens":8}
            r=cascade({"type":"draft","op":"rewrite","text":"synthetic"},
                      backends={"swift":fake(s),"original":fake(o)},verify=lambda _,v:v=="accepted",
                      budget=Budget(attempts=attempts))
            good+=r["route"]==want and r["model_calls"]==calls and (r["final"]==(want!="review"))
        assert good==5
        summary["simulated_cascade_cases"]=good
        summary["actual_network_calls"]=0
        # Public real research files; change an invented copy, not a real source.
        paths=[str(f.relative_to(ROOT)) for f in sorted((ROOT/"Citron-300").glob("*.md"))]
        before=snapshot_files(ROOT,paths)
        old,ack=apply_packet(None,packet(before));assert old==before
        after=dict(before);changed=next(iter(after));after[changed]+="\nSynthetic test update only.\n"
        full=packet(after);delta=packet(after,ack)
        reconstructed,next_ack=apply_packet(old,delta);assert reconstructed==after and next_ack==acknowledgment(after)
        fbytes=len(canonical(full).encode());dbytes=len(canonical(delta).encode())
        same=packet(after,next_ack);sbytes=len(canonical(same).encode())
        ackbytes=len(canonical(next_ack).encode())
        summary["incremental"]={"files":len(paths),"full_packet_bytes":fbytes,"one_changed_file_delta_bytes":dbytes,
                                "unchanged_delta_bytes":sbytes,"changed_reduction_pct":round(100*(1-dbytes/fbytes),2),
                                "unchanged_reduction_pct":round(100*(1-sbytes/fbytes),2),"ack_bytes":ackbytes,
                                "changed_roundtrip_reduction_pct":round(100*(1-(dbytes+ackbytes)/(fbytes+ackbytes)),2),
                                "unchanged_roundtrip_reduction_pct":round(100*(1-(sbytes+ackbytes)/(fbytes+ackbytes)),2),
                                "exact_reconstruction":True}
    if not args.check:(D/"results.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))

if __name__=="__main__":go()
