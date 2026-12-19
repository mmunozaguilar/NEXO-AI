"""Conservative, hardware-independent source routing and lexical baselines."""
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import compartido as core

STOP=set("a an and are as at be by can do does for from how in is it of on or should that the to what when where which who with you y de del la las el los en un una unos unas por para con al se su sus que qué cual cuál como cómo cuando cuándo donde dónde cuanto cuánto cuales cuáles cuántos cuántas".split())
CROSS=re.compile(r"\b(?:compar\w*|contrast\w*|versus|vs|frente|across|between|ambos)\b",re.I)

def words(text):
    t="".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))
    return [w for w in re.findall(r"[a-z0-9_]+",t) if len(w)>1 and w not in STOP]

def resolve_files(root, paths):
    root=Path(root).resolve()
    if not paths or len(paths)>60:
        raise ValueError("Use 1–60 source files")
    resolved=[]
    for p in paths:
        f=(root/p).resolve()
        if (not f.is_relative_to(root) or
            any(x.startswith(".") for x in f.relative_to(root).parts) or
            f.suffix not in {".md",".txt",".py",".rb",".log",".csv"} or not f.is_file()):
            raise ValueError("Use visible text files inside the corpus")
        if f not in resolved:
            resolved.append(f)
    if sum(f.stat().st_size for f in resolved)>4_000_000:
        raise ValueError("Corpus maximum is 4 MB")
    return resolved

def render(root,f,start,lines):
    return f"=== {f.relative_to(root)}:{start+1} ===\n"+"\n".join(lines)

def complete(root,files):
    return "Contexto completo\n"+"\n".join(render(root,f,0,f.read_text(errors="replace").splitlines())+"\n" for f in files).rstrip()+"\n"

@dataclass(frozen=True)
class Selection:
    text: str
    route: str
    sources: tuple[str,...]

def explicit_sources(question,files):
    """Only names explicitly present, never infer a source from a predicted answer.

    Full filename stems match case-insensitively. A distinctive, capitalized
    leading stem word is a weaker explicit name; require uniqueness.
    """
    qfold=question.casefold()
    tokens=Counter(w for f in files for w in set(words(f.stem)))
    found=[]
    for f in files:
        stem=f.stem.casefold()
        literal=re.search(r"(?<![\w-])"+re.escape(stem)+r"(?![\w-])",qfold)
        first=re.split(r"[^a-zA-Z0-9]+",f.stem)[0]
        named=(len(first)>=4 and tokens[first.casefold()]==1 and
               re.search(r"(?<!\w)"+re.escape(first[0].upper()+first[1:])+r"(?!\w)",question))
        if literal or named:
            found.append(f)
    return found

def select(question,root,paths):
    """Prefer full explicitly scoped sources; otherwise expand to full corpus.

    Confidence is scope-based, not a probability of correctness. A comparison
    lacking two explicit sources does not silently discard possible evidence.
    No external model or network is required.
    """
    if not question.strip():
        raise ValueError("Question is empty")
    root=Path(root).resolve()
    files=resolve_files(root,paths)
    named=explicit_sources(question,files)
    if not named:
        chosen=files; route="full_uncertain_scope"
    elif CROSS.search(question) and len(named)<2 and len(files)>1:
        chosen=files; route="full_ambiguous_comparison"
    else:
        chosen=named; route="explicit_source"
    return Selection(complete(root,chosen),route,tuple(str(f.relative_to(root)) for f in chosen))

def chunks(root,files):
    """Whole heading sections, otherwise bounded line windows; no truncation."""
    result=[]
    for f in files:
        lines=f.read_text(errors="replace").splitlines()
        starts=[i for i,x in enumerate(lines) if re.match(r"^#{1,6}\s",x)]
        if not starts:
            starts=list(range(0,len(lines),12))
        elif starts[0]!=0:
            starts.insert(0,0)
        for start,end in zip(starts,starts[1:]+[len(lines)]):
            if any(x.strip() for x in lines[start:end]):
                result.append((f,start,lines[start:end]))
    return result

def lexical_baseline(question,root,paths,method="bm25",top_k=3):
    """Conventional top-k sparse retrieval baseline; TF-IDF is not semantic."""
    root=Path(root).resolve()
    files=resolve_files(root,paths)
    entries=chunks(root,files)
    terms=[Counter(words(f.stem.replace("-"," ")+" "+"\n".join(lines))) for f,_,lines in entries]
    q=Counter(words(question)); n=len(terms)
    if not n: return "No source fragments"
    df=Counter(t for d in terms for t in d)
    avg=sum(sum(d.values()) for d in terms)/n or 1
    def bm25(d):
        return sum(math.log(1+(n-df[t]+.5)/(df[t]+.5))*d[t]*2.2/
                   (d[t]+1.2*(.25+.75*sum(d.values())/avg)) for t in q if d[t])
    def cosine(d):
        weight=lambda t:math.log((n+1)/(df[t]+1))+1
        dot=sum(q[t]*d[t]*weight(t)**2 for t in q)
        a=sum((v*weight(t))**2 for t,v in q.items())
        b=sum((v*weight(t))**2 for t,v in d.items())
        return dot/(a*b)**.5 if a and b else 0
    if method not in ("bm25","tfidf"):
        raise ValueError("Unknown sparse baseline")
    score=bm25 if method=="bm25" else cosine
    ranked=sorted(range(n),key=lambda i:(-score(terms[i]),i))[:top_k]
    return "Fragmentos de búsqueda dispersa\n"+"\n".join(render(root,*entries[i]) for i in ranked)
