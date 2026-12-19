"""Verified snapshot/delta transport for receivers that reconstruct context."""
from pathlib import Path
from router import canonical,digest
import adaptive

def manifest(snapshot):
    if not isinstance(snapshot,dict) or any(not isinstance(k,str) or not isinstance(v,str) for k,v in snapshot.items()):
        raise ValueError("snapshot must map source names to exact text")
    return {k:digest(v.encode()) for k,v in sorted(snapshot.items())}

def acknowledgment(snapshot):
    m=manifest(snapshot)
    return {"manifest":m,"snapshot_sha256":digest(canonical(m).encode())}

def snapshot_files(root,paths):
    root=Path(root).resolve()
    return {f.relative_to(root).as_posix():f.read_bytes().decode("utf-8") for f in adaptive.resolve_files(root,paths)}

def packet(snapshot,ack=None):
    target=acknowledgment(snapshot)
    base=None
    if ack is not None:
        if (not isinstance(ack,dict) or set(ack)!={"manifest","snapshot_sha256"} or
            not isinstance(ack["manifest"],dict) or digest(canonical(ack["manifest"]).encode())!=ack["snapshot_sha256"]):
            raise ValueError("invalid acknowledged manifest; request full")
        base=ack["manifest"]
    changed=snapshot if base is None else {k:v for k,v in snapshot.items() if base.get(k)!=target["manifest"][k]}
    deleted=[] if base is None else sorted(set(base)-set(snapshot))
    return {"kind":"full" if base is None else "delta",
            "base_sha256":None if base is None else ack["snapshot_sha256"],
            "target_sha256":target["snapshot_sha256"],"changed":changed,"deleted":deleted}

def apply_packet(previous,p):
    if set(p)!={"kind","base_sha256","target_sha256","changed","deleted"}:raise ValueError("invalid packet")
    manifest(p["changed"])
    if not isinstance(p["deleted"],list) or any(not isinstance(k,str) for k in p["deleted"]):raise ValueError("invalid deletes")
    if len(set(p["deleted"]))!=len(p["deleted"]) or set(p["changed"])&set(p["deleted"]):raise ValueError("invalid operations")
    if p["kind"]=="full":
        if p["base_sha256"] is not None or p["deleted"]:raise ValueError("invalid full packet")
        result=dict(p["changed"])
    elif p["kind"]=="delta":
        if previous is None or acknowledgment(previous)["snapshot_sha256"]!=p["base_sha256"]:
            raise ValueError("base mismatch; request full")
        result=dict(previous)
        for k in p["deleted"]:
            if k not in result:raise ValueError("unknown deletion")
            del result[k]
        result.update(p["changed"])
    else:raise ValueError("invalid packet kind")
    if acknowledgment(result)["snapshot_sha256"]!=p["target_sha256"]:raise ValueError("target mismatch; request full")
    return result,acknowledgment(result)
