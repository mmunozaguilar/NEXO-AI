"""Optional CPU-only dense BGE-M3 top-3 reference via an operator's Ollama."""
import argparse,collections,json,math,sys,urllib.request
from pathlib import Path
from evaluate import D,ROOT,evidence_found
import adaptive

def embed(texts,model):
    req=urllib.request.Request("http://127.0.0.1:11434/api/embed",
            json.dumps({"model":model,"input":texts,"options":{"num_gpu":0},"keep_alive":0}).encode(),
            {"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=600) as r: result=json.load(r)["embeddings"]
    if len(result)!=len(texts) or not result or not result[0]:
        raise ValueError("Invalid embedding count or dimension")
    dim=len(result[0])
    if any(len(v)!=dim or any(not math.isfinite(x) for x in v) for v in result):
        raise ValueError("Invalid embeddings")
    return result

def rank(query,vectors,k=3):
    def cosine(v):
        a=sum(t*t for t in query);b=sum(t*t for t in v)
        return sum(x*y for x,y in zip(query,v))/(a*b)**.5 if a and b else 0
    return sorted(range(len(vectors)),key=lambda i:(-cosine(vectors[i]),i))[:k]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model",default="bge-m3")
    args=ap.parse_args()
    # Never load a model without the operator explicitly invoking this script.
    bank=json.loads((D/"bank.json").read_text())
    files=sorted((D/"corpus").glob("*.md"))+sorted((ROOT/"Citron-300").glob("*.md"))
    chunks=adaptive.chunks(ROOT,files)
    chunk_text=[f.stem+"\n"+"\n".join(l) for f,_,l in chunks]
    batches=lambda arr:[v for i in range(0,len(arr),16) for v in embed(arr[i:i+16],args.model)]
    vectors=batches(chunk_text)
    queries=batches([r["question"] for r in bank])
    results=[]
    for r,q in zip(bank,queries):
        text="Fragmentos semánticos\n"+"\n".join(adaptive.render(ROOT,*chunks[i]) for i in rank(q,vectors))
        results.append({"id":r["id"],"passed":all(evidence_found(text,e) for e in r["required"]),
                        "bytes":len(text.encode())})
    print(json.dumps({"model":args.model,"top_k":3,"correct":sum(r["passed"] for r in results),
                     "total":len(results),"bytes":sum(r["bytes"] for r in results),
                     "items":results},indent=2))
if __name__=="__main__":main()
