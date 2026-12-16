"""Fast review priorities from stored measurements; not a fresh Scorecard rescore."""
import math
from collections import defaultdict
def finite(x):return type(x) in (float,int) and math.isfinite(x)
def priorities(records):
    rows=[];missing=0
    for r in records:
        m=r.get("metrics") or {}
        follow=m.get("follow");coverage=m.get("beatcov");off=m.get("offgrid")
        if not finite(follow):missing+=1
        concerns=[]
        if finite(off) and off>0:concerns.append("off-grid")
        if finite(coverage) and coverage<.95:concerns.append("beat coverage")
        if finite(follow) and follow<.5:concerns.append("low measured onset fraction")
        rows.append({**{k:r.get(k) for k in ("id","pack","song","difficulty","measured_at","version")},"follow":follow,"beatcov":coverage,"offgrid":off,"concerns":concerns})
    rows.sort(key=lambda r:(not (finite(r["offgrid"]) and r["offgrid"]>0),r["follow"] if finite(r["follow"]) else 2,r["id"] or ""))
    return {"scope":"stored metrics only; not calibrated Scorecard scores or a new source scan","count":len(rows),"missing_follow":missing,"rows":rows}
def timing_summary(observations):
    buckets=defaultdict(lambda:{"hits":[],"computed":[]})
    for r in observations:
        t=r.get("seconds")
        if finite(t) and t>=0 and type(r.get("cache_hit")) is bool:
            buckets[r.get("stage","unknown")]["hits" if r["cache_hit"] else "computed"].append(t)
    return {k:{name:{"count":len(v),"total_seconds":round(sum(v),3),"mean_seconds":round(sum(v)/len(v),3) if v else None} for name,v in g.items()} for k,g in sorted(buckets.items())}
