"""Counts actual local resolutions, distinguishes scenario from metered cost."""
from decimal import Decimal,InvalidOperation

def summarize(results):
    return {"requests":len(results),
            "local_final":sum(r["route"]=="local" and r["final"] for r in results),
            "review":sum(r["route"]=="review" for r in results),
            "local_model_candidates":sum(r["route"]=="local_model_candidate" for r in results),
            "cache_hits":sum(r["cache_hit"] for r in results),
            "cloud_calls":sum(r["cloud_calls"] for r in results),
            "model_calls":sum(r["model_calls"] for r in results),
            "elapsed_ms":round(sum(r["elapsed_ms"] for r in results),4)}

def money(x):
    if not isinstance(x,str):raise ValueError("decimal USD string required")
    try:v=Decimal(x)
    except InvalidOperation as e:raise ValueError("invalid USD amount") from e
    if not v.is_finite() or v<0 or v>1_000_000:raise ValueError("invalid USD amount")
    return v

def compare_metered(baseline,routed):
    """Reconcile caller-supplied actual metered bills for matched, accepted tasks.
    No prices or invoices are fetched, and provenance is not independently verified.
    """
    def index(rows):
        result={}
        for row in rows:
            if (row.get("billing")!="metered_api" or row.get("source")!="actual_usage_export"
                or row.get("accepted") is not True or not isinstance(row.get("task_sha256"),str)
                or not isinstance(row.get("config"),str)):
                raise ValueError("need accepted matched tasks and actual metered-API export")
            key=row["task_sha256"]
            if len(key)!=64 or any(c not in "0123456789abcdef" for c in key) or key in result:raise ValueError("invalid/duplicate task hash")
            result[key]=row
        return result
    a,b=index(baseline),index(routed)
    if not a or a.keys()!=b.keys() or any(a[k]["config"]!=b[k]["config"] for k in a):
        raise ValueError("different tasks/configurations")
    ac=sum((money(x["billed_usd"]) for x in a.values()),Decimal(0))
    bc=sum((money(x["billed_usd"]) for x in b.values()),Decimal(0))
    result={"matched_tasks":len(a),"reported_baseline_billed_usd":str(ac),
            "reported_routed_billed_usd":str(bc),"reported_gross_difference_usd":str(ac-bc),
            "net_difference_usd":None,"provenance":"caller-provided; not independently verified"}
    if all("local_energy_usd" in x for x in [*a.values(),*b.values()]):
        ae=sum((money(x["local_energy_usd"]) for x in a.values()),Decimal(0))
        be=sum((money(x["local_energy_usd"]) for x in b.values()),Decimal(0))
        result["net_difference_usd"]=str(ac+ae-bc-be)
    return result
