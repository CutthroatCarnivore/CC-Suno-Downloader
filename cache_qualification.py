"""Compare isolated cold/warm cache artifacts and report measured stage speed.
Does not execute a build, install a chart, or certify gameplay quality.
"""
import math
from pathlib import Path
from stage_cache import sha

def artifacts(root, items):
    root=Path(root).resolve(strict=True)
    result={}
    for name in items:
        rel=Path(name)
        if rel.is_absolute() or not rel.parts or ".." in rel.parts:
            raise ValueError("Unsafe artifact path")
        p=root/rel
        if any((root.joinpath(*rel.parts[:i])).is_symlink() for i in range(1,len(rel.parts)+1)):
            raise ValueError("Linked artifact")
        if p.is_dir():
            files=list(p.rglob("*"))
            if any(f.is_symlink() for f in files):raise ValueError("Linked artifact")
            files=[f for f in files if f.is_file()]
        elif p.is_file():files=[p]
        else:raise FileNotFoundError(p)
        if not files:raise ValueError("Empty artifact group")
        for f in files:
            if not f.resolve().is_relative_to(root):raise ValueError("Unsafe artifact")
            result[f.relative_to(root).as_posix()]=sha(f)
    if not result:raise ValueError("Empty artifact list")
    return result

def compare(cold,warm,items,cold_metric,warm_metric):
    a=Path(cold).resolve(strict=True);b=Path(warm).resolve(strict=True)
    if a==b or a.is_relative_to(b) or b.is_relative_to(a):
        raise ValueError("Expected separate artifact destinations")
    if cold_metric.get("cache_hit") is not False or warm_metric.get("cache_hit") is not True:
        raise ValueError("Missing cold/warm evidence")
    if not cold_metric.get("key") or cold_metric["key"]!=warm_metric.get("key") or cold_metric.get("stage")!=warm_metric.get("stage"):
        raise ValueError("Cache identity mismatch")
    x,y=cold_metric["seconds"],warm_metric["seconds"]
    if any(type(t) not in (float,int) or not math.isfinite(t) or t<=0 for t in (x,y)):
        raise ValueError("Invalid measured duration")
    left,right=artifacts(a,items),artifacts(b,items)
    if left!=right:raise ValueError("Artifact membership or content differs")
    return {"status":"identical_artifacts","stage":cold_metric["stage"],"cache_key":cold_metric["key"],"files_verified":len(left),"cold_seconds":x,"warm_seconds":y,"stage_speedup":round(x/y,3),"independent_qc_required":True}
