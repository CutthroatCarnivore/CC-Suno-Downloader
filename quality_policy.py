"""Conservative Scorecard-directed difficulty candidate selection.
No timing, note or release changes are made by this module.
"""
import math
PROTECTED=("sync","grid","gaps","density","stream")
def finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def review(report):
    result={}
    for difficulty,r in report.get("charts",{}).items():
        cats=r.get("categories",{})
        weak=sorted((k for k,v in cats.items() if finite(v) and v<99.5),key=lambda k:cats[k])
        if weak or r.get("flags"):
            task=[]
            if "sync" in weak:task.append("timing: inspect sync-lock confidence, never change grid using a global tempo proxy")
            if "follow" in weak:task.append("rhythm: regenerate only affected difficulty from actual onset/beat evidence")
            if "fresh" in weak or "variety" in weak:task.append("footing: rerun native patterns/keeper pass with fresh-phrase weights")
            if any(k in weak for k in ("gaps","density","stream")):task.append("flow: adjust phrase runs and recovery, retain meter/coverage")
            if "grid" in weak:task.append("grid: hard validation before any candidate is retained")
            result[difficulty]={"score":r.get("score"),"weak_categories":weak,"actions":task,"flags":r.get("flags",[])}
    return result
def choose(old,new):
    if not finite(old.get("score")) or not finite(new.get("score")):return False,"unmeasured"
    if old.get("meter")!=new.get("meter"):return False,"written meter changed"
    if set(new.get("flags",[]))-set(old.get("flags",[])):return False,"new Scorecard flag"
    for k in PROTECTED:
        a=old.get("categories",{}).get(k);b=new.get("categories",{}).get(k)
        if finite(a) and (not finite(b) or b<a-0.05):return False,"protected category regressed: "+k
    if new["score"]<=old["score"]+0.05:return False,"no meaningful improvement"
    return True,"higher independent score with protected categories retained"
