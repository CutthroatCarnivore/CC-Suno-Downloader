"""Conservative rhythm proposal screening, before native note/hold generation.
Tap-only grid metrics are proxies, not independent Scorecard measurements.
"""
import math
from numbers import Integral

def measure(rows,hits,*,pulse_rows=48):
    rows=list(rows)
    if len(rows)<2 or any(not isinstance(x,Integral) or isinstance(x,bool) or x<0 or x%12 for x in rows) or any(b<=a for a,b in zip(rows,rows[1:])):raise ValueError("Expected strictly increasing sixteenth-grid rows")
    if pulse_rows not in (48,96):raise ValueError("Unsupported pulse")
    if rows[-1]//12>=len(hits):raise ValueError("Row outside onset evidence")
    gaps=[b-a for a,b in zip(rows,rows[1:])]
    return {"steps":len(rows),"onset_share":sum(bool(hits[r//12]) for r in rows)/len(rows),"max_gap_pulses":max(gaps)/pulse_rows,"tap_coverage":sum(x for x in gaps if x<=pulse_rows)/sum(gaps)}

def screen(baseline,candidates,hits,*,pulse_rows=48):
    base=measure(baseline,hits,pulse_rows=pulse_rows)
    report=[];eligible=[]
    for i,rows in enumerate(candidates):
        try:m=measure(rows,hits,pulse_rows=pulse_rows)
        except ValueError as e:report.append({"index":i,"eligible":False,"reason":str(e)});continue
        reasons=[]
        if m["onset_share"]<=base["onset_share"]+1e-12:reasons.append("no onset-share improvement")
        if m["max_gap_pulses"]>base["max_gap_pulses"]+1e-12:reasons.append("max tap gap regressed")
        if m["tap_coverage"]<base["tap_coverage"]-1e-12:reasons.append("tap coverage regressed")
        report.append({"index":i,"eligible":not reasons,"reasons":reasons,"metrics":m})
        if not reasons:eligible.append((m["onset_share"],m["tap_coverage"],-m["max_gap_pulses"],-i,i))
    return {"scope":"tap-only proposal proxy; final independent metrics and footing required","baseline":base,"proposals":report,"selected":max(eligible)[-1] if eligible else None}

def final_gap_gate(old,new):
    for k in ("beatcov","gapbeats"):
        a=old.get("metrics",{}).get(k);b=new.get("metrics",{}).get(k)
        if not isinstance(a,(int,float)) or not isinstance(b,(int,float)) or not math.isfinite(a) or not math.isfinite(b):return False,"missing independent "+k
        if (k=="beatcov" and b<a-1e-9) or (k=="gapbeats" and b>a+1e-9):return False,"independent "+k+" regressed"
    return True,"independent coverage and gap retained"
