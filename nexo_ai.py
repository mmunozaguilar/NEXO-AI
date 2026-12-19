#!/usr/bin/env python3
"""NEXO-AI public interface: explicit workspace and opt-in local LLM."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent/"NEXO"))
import compartido as core
import auxiliar as aux
import adaptive

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("files",nargs="+")
    parser.add_argument("--root",type=Path,default=Path.cwd(),help="Corpus root")
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--complete",action="store_true")
    modes.add_argument("--literal",action="store_true",help="Historical lexical selector")
    modes.add_argument("--local-selector",action="store_true",
                       help="Send candidate fragments to your already-running exclusive local API")
    args=parser.parse_args()
    core.ROOT=args.root.resolve()
    try:
        if not (args.complete or args.literal or args.local_selector):
            evidence=adaptive.select(args.question,core.ROOT,args.files).text
        else:
            evidence=core.docs(args.question,args.files,literal=not args.complete,full=args.complete)
            if evidence.startswith("Búsqueda literal · evidencia parcial\nSin coincidencias"):
                evidence=core.docs(args.question,args.files,full=True)
        if args.local_selector:
            # Explicit opt-in: the operator manages GPU exclusivity; no private
            # Mesa DB or device-specific busy counter is used by the public CLI.
            aux.disponibilidad=lambda:""
            evidence=aux.elegir(args.question,evidence)
        print(evidence)
    except (OSError,ValueError) as exc:
        parser.error(str(exc))

if __name__=="__main__":
    main()
