"""Deterministic routing and abstention benchmark; no model or network allowed."""
import argparse,hashlib,json,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(ROOT/"NEXO"))
from router import route,Memory,canonical
from economics import summarize

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--check",action="store_true")
    args=ap.parse_args()
    for line in (D/"frozen.sha256").read_text().splitlines():
        h,p=line.split("  ",1);assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    bank=json.loads((D/"bank.json").read_text())
    rounds={}
    def run(label,mem):
        t=time.perf_counter()
        outcomes=[route(b["task"],D/"fixtures",["inventory.json"],mem) for b in bank]
        rows=[]
        for b,r in zip(bank,outcomes):
            expected=b["expected_route"]
            correct=(r["route"]==expected and r["final"]==(expected=="local") and
                     (expected!="local" or canonical(r.get("result"))==canonical(b["expected_result"])))
            rows.append({"id":b["id"],"passed":correct,"expected_route":expected,**r})
        summary=summarize(outcomes)
        summary.update(correct=sum(r["passed"] for r in rows),
                       false_final=sum(r["final"] and not r["passed"] for r in rows),
                       wall_ms=round((time.perf_counter()-t)*1000,4))
        rounds[label]={"summary":summary,"rows":rows}
    # Any accidental attempt to use sockets fails the evaluation immediately.
    with patch("socket.socket",side_effect=AssertionError("network forbidden")),tempfile.TemporaryDirectory() as d:
        run("uncached",None)
        memory=Memory(Path(d)/"memory.sqlite")
        try:
            run("cold",memory);run("warm",memory)
        finally:memory.close()
    expected={"requests":63,"local_final":40,"review":20,"local_model_candidates":3,
              "cloud_calls":0,"model_calls":0,"correct":63,"false_final":0}
    for label,v in rounds.items():
        for key,value in expected.items():assert v["summary"][key]==value,(label,key,v["summary"])
        assert v["summary"]["cache_hits"]==(40 if label=="warm" else 0)
    report={"rounds":rounds,"hypothetical_all_cloud_calls_per_round":63,
            "verified_local_final_tasks_per_round":40,
            "potential_avoided_cloud_requests_if_all_would_have_been_remote":40,
            "actual_router_paid_requests":0,"actual_router_cloud_api_charge_usd":"0",
            "verified_invoice_savings_usd":None,"energy_cost_usd":None}
    if not args.check:(D/"results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v["summary"] for k,v in rounds.items()},indent=2))

if __name__=="__main__":main()
