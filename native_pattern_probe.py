#!/usr/bin/env python3
"""Validate and compare public synthetic native pattern receipts; no production data."""
import argparse,json
from pathlib import Path

SCOPE="synthetic GrooveAuthor native pattern generation and expressed footing"
SPECS=((101,1,16),(102,2,24),(103,2,32),(104,4,48),(105,4,64))
def validate(r):
    if r.get("scope")!=SCOPE or r.get("pad_loaded") is not True or r.get("graph_loaded") is not True:
        raise ValueError("Wrong probe scope or runtime failed")
    patterns=r["patterns"]
    if len(patterns)!=len(SPECS):raise ValueError("Incomplete pattern set")
    total=alternating=0
    for p,(seed,subdivision,count) in zip(patterns,SPECS):
        if (p["seed"],p["subdivision"],p["count"])!=(seed,subdivision,count):raise ValueError("Unexpected pattern parameters")
        first=192;spacing=48//subdivision;last=first+(count-1)*spacing
        if (p["first"],p["last"])!=(first,last) or len(p["notes"])!=count:raise ValueError("Unexpected range/count")
        for i,n in enumerate(p["notes"]):
            if len(n)!=2 or any(type(v)!=int for v in n) or n[0]!=first+i*spacing or not 0<=n[1]<=3:raise ValueError("Bad note row/lane")
        f=p["footing"];types=f["stepTypes"]
        if f["alternating"]!=count-1 or f["same"]!=0 or f["other"]!=0 or sum(types.values())!=count:
            raise ValueError("Independent footing did not pass")
        if not set(types)<={"NewArrow","SameArrow"}:raise ValueError("Unexpected step type")
        total+=count;alternating+=f["alternating"]
    return {"patterns":len(patterns),"notes":total,"alternating_transitions":alternating}
def compare(a,b):
    summary=validate(a);validate(b)
    same=all(x==y for x,y in zip(a["patterns"],b["patterns"]))
    return {**summary,"identical_pattern_and_footing_receipts":same,"pass":same}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("receipt");p.add_argument("--compare");a=p.parse_args()
    r=json.loads(Path(a.receipt).read_text())
    report=compare(r,json.loads(Path(a.compare).read_text())) if a.compare else {**validate(r),"pass":True}
    print(json.dumps(report,indent=2));return 0 if report["pass"] else 1
if __name__=="__main__":raise SystemExit(main())
