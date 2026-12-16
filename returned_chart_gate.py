"""Structural acceptance gate for returned candidate data, before local SSC generation and QC.
This does not establish remote provenance, independent Scorecard quality, or release readiness.
"""
import math
TIERS=("Beginner","Easy","Medium","Hard","Challenge")
LADDER={"Beginner":(7,7),"Easy":(8,8),"Medium":(9,10),"Hard":(10,11),"Challenge":(11,12)}
def validate(candidate,timing,preset_hashes,native):
    if candidate.get("ga_native_success") is not True or native.get("success") is not True:
        raise ValueError("Native generation did not succeed")
    if candidate.get("slot")!="N001":raise ValueError("Unexpected one-song slot")
    for k in ("bpm","offset"):
        a=candidate.get(k);b=timing.get(k)
        if type(a) not in (int,float) or type(b) not in (int,float) or not math.isfinite(a) or abs(a-b)>1e-8:raise ValueError("Timing mismatch: "+k)
    if candidate["bpm"]<=0 or timing["dur"]<=0:raise ValueError("Invalid timing")
    if {k:v.get("sha256") for k,v in candidate.get("presets",{}).items()}!=preset_hashes:raise ValueError("Effective preset mismatch")
    charts=candidate.get("charts",{})
    if set(charts)!=set(TIERS):raise ValueError("Wrong difficulty set")
    counts={}
    for d in TIERS:
        c=charts[d];rows=c["rows"];seq=c["seq"];m=c["meter"]
        if type(m)!=int or not LADDER[d][0]<=m<=LADDER[d][1]:raise ValueError("Meter gate: "+d)
        if not rows or len(rows)!=len(seq) or any(type(r)!=int or r<0 or r%12 for r in rows) or any(a>=b for a,b in zip(rows,rows[1:])):raise ValueError("Invalid rows: "+d)
        if any(type(p)!=int or not 0<=p<4 for p in seq) or any(a==b for a,b in zip(seq,seq[1:])):raise ValueError("Invalid lanes or repeated arrows: "+d)
        if rows[-1]/48*60/candidate["bpm"]-candidate["offset"]>=timing["dur"]:raise ValueError("Note outside audio: "+d)
        mapping=dict(zip(rows,seq));previous={}
        for pair in sorted(c.get("holds",[])):
            if len(pair)!=2 or any(type(r)!=int or r%12 for r in pair):raise ValueError("Invalid hold")
            s,e=pair
            if s not in mapping or not s<e or e/48*60/candidate["bpm"]-candidate["offset"]>=timing["dur"]:raise ValueError("Hold range")
            lane=mapping[s]
            if s<previous.get(lane,-1) or any(s<r<=e and p==lane for r,p in mapping.items()):raise ValueError("Hold overlaps lane")
            previous[lane]=e
        counts[d]=len(rows)
    if not all(counts[a]<counts[b] for a,b in zip(TIERS,TIERS[1:])):raise ValueError("Step-count ladder failed")
    if counts["Challenge"]<round(1.10*counts["Hard"]):raise ValueError("Challenge density ladder failed")
    return {"status":"structural_review_passed","counts":counts,"meters":{d:charts[d]["meter"] for d in TIERS},"independent_qc_required":True,"release_ready":False}
