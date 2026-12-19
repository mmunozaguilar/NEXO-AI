#!/usr/bin/env python3
"""Build or reconstruct acknowledged context packets; no cloud transport."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/"NEXO"))
from router import strict_json
from incremental import snapshot_files,packet,apply_packet
def load(path):
    with path.open("rb") as f:data=f.read(8_000_001)
    if len(data)>8_000_000:raise ValueError("state too large")
    return strict_json(data.decode())
def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    send=sub.add_parser("send");send.add_argument("--root",type=Path,required=True);send.add_argument("--ack",type=Path);send.add_argument("files",nargs="+")
    recv=sub.add_parser("apply");recv.add_argument("--previous",type=Path)
    a=p.parse_args()
    try:
        if a.action=="send":out=packet(snapshot_files(a.root,a.files),load(a.ack) if a.ack else None)
        else:
            data=sys.stdin.buffer.read(8_000_001)
            if len(data)>8_000_000:raise ValueError("packet too large")
            snapshot,ack=apply_packet(load(a.previous) if a.previous else None,strict_json(data.decode()))
            out={"snapshot":snapshot,"ack":ack}
        print(json.dumps(out,ensure_ascii=False,separators=(",",":")))
    except (OSError,ValueError,TypeError,KeyError) as exc:p.error(str(exc))
if __name__=="__main__":main()
