"""Replay frozen evidence coverage and byte totals, without calling any model."""
import json
import os
import subprocess
import sys
from pathlib import Path
D=Path(__file__).resolve().parent
expected={"local":48677,"full":262956,"original":32462,"swift":24346}
for mode,n in expected.items():
    env=dict(os.environ)
    if mode in ("original","swift"):
        env["INDICES"]=mode+".json"
    result=subprocess.run([sys.executable,"-I",str(D/"validar.py"),
                           "auto" if mode in ("original","swift") else mode,"."],
                           cwd=D,env=env,capture_output=True,text=True,check=True)
    label,score,size,calls=result.stdout.splitlines()[-1].split()
    assert int(score)==12 and int(size)==n, result.stdout
    assert int(calls)==(11 if mode in ("original","swift") else 0)
    print(f"{mode}: {score}/12, {size} bytes, calls replayed={calls}")
