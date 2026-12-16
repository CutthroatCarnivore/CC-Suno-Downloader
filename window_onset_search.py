"""Bounded baseline-preserving onset search over coordinated note windows.
Tap-only constraints are proxies; final independent scoring and footing required.
"""
from numbers import Integral
from rhythm_prefilter import measure

def optimize(rows,hits,*,pulse_rows=48,stream_gap=12,window=4,passes=2):
    rows=list(rows)
    source=[int(x) for x in rows] if all(isinstance(x,Integral) and not isinstance(x,bool) for x in rows) else list(rows)
    hits=list(hits)
    base=measure(source,hits,pulse_rows=pulse_rows)
    if not 2<=window<=5 or not 1<=passes<=3 or not 12<=stream_gap<=192:raise ValueError("Invalid search bounds")
    rows=source.copy();maxgap=max(b-a for a,b in zip(source,source[1:]))
    def hit(x):return int(bool(hits[x//12]))
    def metrics(xs):
        gaps=[b-a for a,b in zip(xs,xs[1:])]
        return sum(g for g in gaps if g<=pulse_rows),sum(g<=stream_gap for g in gaps)
    windows=0;accepted=0
    for _ in range(passes):
        changed=0
        for start in range(1,len(rows)-1):
            stop=min(start+window,len(rows)-1)
            if stop-start<2:continue
            left,right=rows[start-1],rows[stop]
            current=rows[start:stop];oldcov,oldstream=metrics([left]+current+[right])
            oldhits=sum(map(hit,current))
            states={(left,0,0):(0,0,())}
            for i in range(start,stop):
                options=[x for x in range(source[i]-24,source[i]+25,12) if left<x<right and x>=0 and x//192==source[i]//192 and x//12<len(hits)]
                nxt={}
                for (prev,cov,stream),(h,shift,path) in states.items():
                    for x in options:
                        g=x-prev
                        if not 0<g<=maxgap:continue
                        key=(x,cov+(g if g<=pulse_rows else 0),stream+int(g<=stream_gap))
                        val=(h+hit(x),shift-abs(x-source[i]),path+(x,))
                        if key not in nxt or val>nxt[key]:nxt[key]=val
                states=nxt
            windows+=1;best=None
            for (prev,cov,stream),val in states.items():
                g=right-prev
                if not 0<g<=maxgap or cov+(g if g<=pulse_rows else 0)<oldcov or stream+int(g<=stream_gap)<oldstream or val[0]<=oldhits:continue
                if best is None or val>best:best=val
            if best:
                rows[start:stop]=best[2];changed+=1;accepted+=1
        if not changed:break
    final=measure(rows,hits,pulse_rows=pulse_rows)
    assert len(rows)==len(source) and rows[0]==source[0] and rows[-1]==source[-1]
    assert all(x//192==y//192 and abs(x-y)<=24 for x,y in zip(rows,source))
    assert final["onset_share"]>=base["onset_share"] and final["tap_coverage"]>=base["tap_coverage"]-1e-12 and final["max_gap_pulses"]<=base["max_gap_pulses"]
    assert metrics(rows)[1]>=metrics(source)[1]
    return {"rows":rows,"baseline":base,"proposal":final,"moved":sum(x!=y for x,y in zip(rows,source)),"windows":windows,"accepted_windows":accepted,"scope":"bounded tap-only onset search, not independent QC"}
