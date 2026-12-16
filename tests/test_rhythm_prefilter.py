import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rhythm_prefilter import screen,final_gap_gate
hits=[False,True,True,True,False,True,True,True,False,True,True]
r=screen([0,48,96],[[12,48,84],[12,96,108],[12,36,60,84],[12,12]],hits)
assert r["selected"]==2
assert not r["proposals"][1]["eligible"] and not r["proposals"][3]["eligible"]
assert screen([12,36,60,84],[[12,36,60,84]],hits)["selected"] is None
old={"metrics":{"beatcov":.9,"gapbeats":2}}
assert final_gap_gate(old,{"metrics":{"beatcov":.91,"gapbeats":2}})[0]
assert not final_gap_gate(old,{"metrics":{"beatcov":.89,"gapbeats":2}})[0]
assert not final_gap_gate(old,{"metrics":{"beatcov":.9,"gapbeats":3}})[0]
assert not final_gap_gate(old,{})[0]
print("Rhythm proxy filtering, deterministic ranking, missing evidence and independent gap gate tests passed.")
