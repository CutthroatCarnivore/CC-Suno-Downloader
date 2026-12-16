#!/usr/bin/env python3
"""Rank stored chart quality records for review; never join by title or dispatch repairs."""
import argparse,collections,json,math
from pathlib import Path
from creative_plan import read,atomic,sha
TIERS=("Medium","Hard","Challenge")
def rank(report,threshold=80):
    if type(threshold) not in (int,float) or not math.isfinite(threshold) or not 0<=threshold<=100:raise ValueError("Invalid threshold")
    seen=set();groups={};excluded=collections.Counter()
    for r in report["rows"]:
        k=r["key"]
        if not isinstance(k,str) or not k or k in seen:raise ValueError("Duplicate or invalid chart key")
        seen.add(k);d=r["difficulty"];s=r["score"]
        if type(s) not in (int,float) or not math.isfinite(s) or not 0<=s<=100:raise ValueError("Invalid score")
        if d not in TIERS:excluded["other_tier"]+=1;continue
        if s>=threshold:excluded["at_or_above_threshold"]+=1;continue
        flags=r.get("flags",[]);cats=r.get("categories",{})
        timing=any(type(cats.get(k)) not in (int,float) or not math.isfinite(cats[k]) or cats[k]<99.5 for k in ("sync","grid"))
        action="timing_review" if timing or any("off-grid" in f or "no audio check" in f for f in flags) else "flag_review" if flags else "isolated_candidate_review"
        key=(r["pack"],r["song"])
        item={**r,"action":action,"deficit":round(threshold-s,4)}
        groups.setdefault(key,[]).append(item)
    rows=[]
    for (pack,song),v in groups.items():
        v.sort(key=lambda r:(r["score"],TIERS.index(r["difficulty"]),r["key"]))
        rows.append({"pack":pack,"song":song,"chart_keys":[r["key"] for r in v],"records":v,"lowest_score":v[0]["score"],"total_deficit":round(sum(r["deficit"] for r in v),4),"exact_recording_id":"unresolved; verify origin before staging"})
    rows.sort(key=lambda r:(-r["total_deficit"],r["lowest_score"],r["pack"],r["song"]))
    return {"scope":"stored measurement review; not fresh measurement, exact recording join, or repair execution","threshold":threshold,"tiers":list(TIERS),"groups":rows,"counts":{"groups":len(rows),"records":sum(len(x["records"]) for x in rows),"actions":dict(collections.Counter(r["action"] for x in rows for r in x["records"])),"excluded":dict(excluded)}}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("report");p.add_argument("--out",required=True);p.add_argument("--threshold",type=float,default=80);a=p.parse_args()
    r=rank(read(a.report),a.threshold);r["source_sha256"]=sha(a.report);atomic(a.out,r);print(json.dumps(r["counts"],indent=2))
