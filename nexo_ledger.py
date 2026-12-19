#!/usr/bin/env python3
"""Opt-in, metadata-only prospective cost ledger. Never calls a model."""
import argparse,json,os,sqlite3,uuid
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path

AGENTS=("astra","claude","gemini","deepseek","qwen","mario","other","unspecified")

def now():
    return datetime.now(timezone.utc).isoformat()

def amount(value):
    if value is None:return None
    if not isinstance(value,str):raise ValueError("use a decimal string")
    d=Decimal(value)
    if not d.is_finite() or d<0 or d>1000000:raise ValueError("invalid amount")
    return str(d)

def connect(path):
    # Explicit private destination; do not create world-readable metadata.
    fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        if os.fstat(fd).st_mode&0o077:raise ValueError("ledger permissions must be 0600")
    finally:os.close(fd)
    db=sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS jobs(
        id TEXT PRIMARY KEY, arm TEXT NOT NULL, started TEXT NOT NULL,
        finished TEXT, route TEXT, accepted INTEGER, cloud_calls INTEGER,
        corrections INTEGER, billed_usd TEXT, energy_usd TEXT, billing TEXT)""")
    # Serialize the backwards-compatible migration across concurrent clients.
    with db:
        db.execute("BEGIN IMMEDIATE")
        if "agent" not in {r[1] for r in db.execute("PRAGMA table_info(jobs)")}:
            db.execute("ALTER TABLE jobs ADD COLUMN agent TEXT NOT NULL DEFAULT 'unspecified'")
    return db

def start(db,arm,agent="unspecified"):
    if arm not in ("baseline","routed"):raise ValueError("invalid arm")
    if agent not in AGENTS:raise ValueError("invalid agent")
    key=uuid.uuid4().hex
    with db:db.execute("INSERT INTO jobs(id,arm,started,agent) VALUES(?,?,?,?)",(key,arm,now(),agent))
    return key

def finish(db,key,route,accepted,calls,corrections,billing,billed=None,energy=None):
    if route not in ("cpu","local-model","cloud","mixed","abandoned"):raise ValueError("invalid route")
    if billing not in ("metered","subscription","offline","unknown"):raise ValueError("invalid billing")
    if type(accepted) is not bool or any(n is not None and (type(n) is not int or n<0) for n in (calls,corrections)):
        raise ValueError("invalid status or counts")
    if (route in ("cpu","local-model") and calls!=0) or (route in ("cloud","mixed") and calls==0):
        raise ValueError("route/call mismatch")
    if (billing=="offline" and calls!=0) or (route=="abandoned" and accepted):
        raise ValueError("invalid offline/abandoned status")
    billed=amount(billed);energy=amount(energy)
    if billed is not None and billing!="metered":raise ValueError("billed USD only for actual metered charges")
    if billing=="offline":billed="0"
    with db:
        c=db.execute("""UPDATE jobs SET finished=?,route=?,accepted=?,cloud_calls=?,corrections=?,
            billing=?,billed_usd=?,energy_usd=? WHERE id=? AND finished IS NULL""",
            (now(),route,int(accepted),calls,corrections,billing,billed,energy,key))
        if c.rowcount!=1:raise ValueError("unknown or already completed job")

def report(db,agent=None):
    db.row_factory=sqlite3.Row
    out={}
    for arm in ("baseline","routed"):
        rows=list(db.execute("SELECT * FROM jobs WHERE arm=?"+(" AND agent=?" if agent else ""), (arm,agent) if agent else (arm,)))
        done=[r for r in rows if r["finished"]]
        n=sum(r["accepted"] for r in done)
        def total(field):
            return sum((Decimal(r[field]) for r in done),Decimal(0)) if done and all(r[field] is not None for r in done) else None
        billed,energy=total("billed_usd"),total("energy_usd")
        # Include failed work and corrections in cost numerator, not just successes.
        complete=len(done)==len(rows)
        def count(field):
            return sum(r[field] for r in done) if all(r[field] is not None for r in done) else None
        local_accepted=sum(r["accepted"] for r in done if r["route"] in ("cpu","local-model") and r["billing"]=="offline")
        durations=[max(0,(datetime.fromisoformat(r["finished"])-datetime.fromisoformat(r["started"])).total_seconds()) for r in done]
        out[arm]={"started":len(rows),"pending":len(rows)-len(done),"accepted":n,
            "not_accepted":len(done)-n,
            "accepted_pct_closed":round(100*n/len(done),2) if done else None,
            "offline_accepted":local_accepted,
            "offline_accepted_pct_closed":round(100*local_accepted/len(done),2) if done else None,
            "route_counts":{route:sum(r["route"]==route for r in done) for route in ("cpu","local-model","cloud","mixed","abandoned")},
            "telemetry_coverage":{field:sum(r[field] is not None for r in done) for field in ("cloud_calls","corrections","billed_usd","energy_usd")},
            "elapsed_to_closure_seconds":round(sum(durations),3) if done else None,
            "cloud_calls":count("cloud_calls"),
            "corrections":count("corrections"),
            "reported_billed_usd":str(billed) if billed is not None else None,
            "reported_energy_usd":str(energy) if energy is not None else None,
            "reported_billed_per_accepted":str(billed/n) if complete and n and billed is not None else None,
            "reported_total_per_accepted":str((billed+energy)/n) if complete and n and billed is not None and energy is not None else None}
    return {"arms":out,"provenance":"operator-reported; no invoice verification or causal comparison"}

def observed_count(value):
    if value=="unknown":return None
    return int(value)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True,type=Path)
    sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("start");s.add_argument("--arm",choices=["baseline","routed"],required=True);s.add_argument("--agent",choices=AGENTS,default="unspecified")
    f=sub.add_parser("finish");f.add_argument("id")
    f.add_argument("--route",required=True,choices=["cpu","local-model","cloud","mixed","abandoned"])
    f.add_argument("--accepted",required=True,choices=["yes","no"])
    f.add_argument("--calls",type=observed_count,required=True);f.add_argument("--corrections",type=observed_count,required=True)
    f.add_argument("--billing",required=True,choices=["metered","subscription","offline","unknown"])
    f.add_argument("--billed-usd");f.add_argument("--energy-usd")
    rep=sub.add_parser("report");rep.add_argument("--agent",choices=AGENTS);rep.add_argument("--by-agent",action="store_true")
    a=p.parse_args()
    try:
        db=connect(a.db)
        try:
            if a.cmd=="start":r={"id":start(db,a.arm,a.agent)}
            elif a.cmd=="finish":
                finish(db,a.id,a.route,a.accepted=="yes",a.calls,a.corrections,a.billing,a.billed_usd,a.energy_usd)
                r={"recorded":True}
            else:
                r=report(db,a.agent)
                if a.by_agent:r["by_agent"]={agent:report(db,agent)["arms"] for agent in AGENTS if db.execute("SELECT 1 FROM jobs WHERE agent=? LIMIT 1",(agent,)).fetchone()}
        finally:db.close()
        print(json.dumps(r,indent=2))
    except (ValueError,ArithmeticError,OSError,sqlite3.Error) as e:p.error(str(e))

if __name__=="__main__":main()
