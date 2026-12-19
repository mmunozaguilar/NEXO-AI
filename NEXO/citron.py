"""Minimal local-only, OpenAI-compatible adapter for the public selector.

It never opens, stops, or changes an inference server. Start your own backend.
"""
import http.client
import json
import os

def request(path, body=None):
    port=int(os.environ.get("NEXO_PORT","8090"))
    if not 1<=port<=65535:
        raise ValueError("Invalid local port")
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=90 if body else 4)
    try:
        c.request("POST" if body else "GET","/v1/"+path,
                  json.dumps(body) if body else None,
                  {"Content-Type":"application/json"})
        r=c.getresponse()
        if r.status!=200:
            raise ValueError(f"Local API HTTP {r.status}")
        return json.loads(r.read(4_000_000))
    finally:
        c.close()

def ask(prompt):
    if not isinstance(prompt,str) or not 1<=len(prompt)<=24000:
        raise ValueError("Invalid prompt length")
    models=request("models")["data"]
    model=os.environ.get("NEXO_MODEL")
    if model is None:
        if len(models)!=1:
            raise ValueError("Set NEXO_MODEL when multiple models are loaded")
        model=models[0]["id"]
    if model not in {m["id"] for m in models}:
        raise ValueError("Requested model is not loaded")
    r=request("chat/completions",dict(model=model,messages=[dict(role="user",content=prompt)],
                max_tokens=2048,stream=False,temperature=0))
    choice=r["choices"][0]
    answer=choice["message"]["content"]
    if choice.get("finish_reason")!="stop" or not isinstance(answer,str) or not answer.strip():
        raise ValueError("Incomplete response")
    return answer.strip()
