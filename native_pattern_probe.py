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
def emit_fixture(receipt,dest):
    """Serialize verified synthetic note rows to a five-chart SSC for local reparse.
    Meter labels are fixture labels, not measured production ratings.
    """
    validate(receipt)
    parts=["#VERSION:0.83;","#TITLE:Synthetic Native Pattern Probe;","#ARTIST:Fixture;","#MUSIC:fixture.wav;","#OFFSET:0;","#BPMS:0=120;"]
    for p,d,m in zip(receipt["patterns"],("Beginner","Easy","Medium","Hard","Challenge"),(7,8,9,11,12)):
        byrow=dict(p["notes"]);measures=[]
        for measure in range(p["last"]//192+1):
            lines=[]
            for i in range(16):
                lane=byrow.get(measure*192+i*12)
                lines.append("0000" if lane is None else "".join("1" if k==lane else "0" for k in range(4)))
            measures.append("\n".join(lines))
        parts.extend(("#NOTEDATA:;","#STEPSTYPE:dance-single;","#DESCRIPTION:synthetic fixture;","#DIFFICULTY:"+d+";","#METER:"+str(m)+";","#NOTES:\n"+",\n".join(measures)+"\n;"))
    with Path(dest).open("x",encoding="utf-8") as f:f.write("\n".join(parts)+"\n")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("receipt");p.add_argument("--compare");p.add_argument("--emit-fixture");a=p.parse_args()
    r=json.loads(Path(a.receipt).read_text())
    report=compare(r,json.loads(Path(a.compare).read_text())) if a.compare else {**validate(r),"pass":True}
    if report["pass"] and a.emit_fixture:emit_fixture(r,a.emit_fixture)
    print(json.dumps(report,indent=2));return 0 if report["pass"] else 1
if __name__=="__main__":raise SystemExit(main())
