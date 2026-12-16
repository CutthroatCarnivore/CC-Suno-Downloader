"""Budgeted chart-repair planning and deterministic candidate selection."""
from quality_policy import choose, finite

ORDER=("Beginner","Easy","Medium","Hard","Challenge")
RHYTHM={"follow","stream","gaps","density"}
ARROW={"fresh","variety"}

def plan(report,budget=3,attempted=()):
    if not isinstance(budget,int) or isinstance(budget,bool) or not 0<=budget<=10:
        raise ValueError("Budget must be 0–10 attempts")
    done=set(tuple(x) for x in attempted)
    tasks=[]
    for diff in ORDER:
        row=report.get("charts",{}).get(diff)
        if not row:continue
        cats=row.get("categories",{})
        if row.get("flags") or any(not finite(cats.get(k)) or cats[k]<99.5 for k in ("sync","grid")):
            continue # timing/grid/flagged charts require separate review
        for mode,keys in (("rhythm",RHYTHM),("arrow",ARROW)):
            weak=[k for k in sorted(keys) if finite(cats.get(k)) and cats[k]<99.5]
            if not weak or (diff,mode) in done:continue
            deficit=sum(100-cats[k] for k in weak)
            tasks.append({"difficulty":diff,"mode":mode,"weak_categories":weak,"deficit":round(deficit,3)})
    return sorted(tasks,key=lambda r:(-r["deficit"],ORDER.index(r["difficulty"]),r["mode"]))[:budget]

def select(baseline,receipts):
    """Receipts are advisory until the assembled emitted chart is independently verified."""
    winners={}
    for r in receipts:
        d=r.get("difficulty")
        if d not in ORDER or d not in baseline.get("charts",{}):continue
        if r.get("recommendation")!="retain_candidate_for_review" or r.get("footing_ok") is not True or r.get("baseline_unchanged") is not True:continue
        if r.get("baseline")!=baseline["charts"][d]:continue
        candidate=r.get("candidate",{})
        if not choose(baseline["charts"][d],candidate)[0]:continue
        old=winners.get(d)
        if old is None or (candidate["score"],str(r.get("stage","")))>(old["candidate"]["score"],str(old.get("stage",""))):
            winners[d]=r
    return {d:winners[d] for d in ORDER if d in winners}

def compare_full(baseline,combined,selected,tolerance=.05):
    """Full remeasure: selected tiers must improve, others must not regress."""
    if set(baseline.get("charts",{}))!=set(ORDER) or set(combined.get("charts",{}))!=set(ORDER):
        return False,"incomplete chart set"
    for d in ORDER:
        a,b=baseline["charts"][d],combined["charts"][d]
        if d in selected:
            ok,why=choose(a,b)
            if not ok:return False,d+": "+why
        else:
            if not finite(a.get("score")) or not finite(b.get("score")) or b["score"]<a["score"]-tolerance:
                return False,d+": untouched tier score regressed"
            if a.get("meter")!=b.get("meter") or set(b.get("flags",[]))-set(a.get("flags",[])):
                return False,d+": untouched tier meter/flags changed"
            for k,v in a.get("categories",{}).items():
                if finite(v) and (not finite(b.get("categories",{}).get(k)) or b["categories"][k]<v-tolerance):
                    return False,d+": untouched category regressed: "+k
    return True,"all independently remeasured tiers passed comparison"
