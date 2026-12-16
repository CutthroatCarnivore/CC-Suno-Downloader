"""Offline repair planning and candidate selection tests."""
import copy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from candidate_planner import plan,select,compare_full,ORDER

def row(score=80):
    return {"meter":8,"score":score,"flags":[],"categories":{"sync":100,"grid":100,"follow":40,"stream":70,"gaps":100,"density":100,"variety":80,"fresh":100}}
b={"charts":{d:row() for d in ORDER}}
assert len(plan(b,2))==2
assert plan(b,0)==[]
assert all(t["mode"]=="rhythm" for t in plan(b,5))
assert ("Beginner","rhythm") not in {(x["difficulty"],x["mode"]) for x in plan(b,10,[("Beginner","rhythm")])}
broken=copy.deepcopy(b);broken["charts"]["Beginner"]["categories"]["sync"]=90
assert all(t["difficulty"]!="Beginner" for t in plan(broken,10))
good=copy.deepcopy(b["charts"]["Easy"]);good["score"]=87;good["categories"]["follow"]=75
receipt={"difficulty":"Easy","baseline":b["charts"]["Easy"],"candidate":good,"footing_ok":True,"baseline_unchanged":True,"recommendation":"retain_candidate_for_review","stage":"fixture"}
assert list(select(b,[receipt]))==["Easy"]
assert not select(b,[{**receipt,"footing_ok":False}])
assert not select(b,[{**receipt,"baseline_unchanged":False}])
assert not select(b,[{**receipt,"baseline":row(79)}])
worse=copy.deepcopy(good);worse["categories"]["sync"]=99
assert not select(b,[{**receipt,"candidate":worse}])
combined=copy.deepcopy(b);combined["charts"]["Easy"]=good
assert compare_full(b,combined,["Easy"])[0]
combined["charts"]["Hard"]["categories"]["variety"]=60
assert not compare_full(b,combined,["Easy"])[0]
print("Candidate planner and full-chart regression tests passed.")
