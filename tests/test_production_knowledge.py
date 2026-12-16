import sys,tempfile,json,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from production_knowledge import build,plan
from creative_plan import atomic
with tempfile.TemporaryDirectory() as t:
 p=Path(t);id=str(uuid.UUID(int=1));other=str(uuid.UUID(int=2))
 atomic(p/"reg.json",{"tracks":{id:{"title":"Same title","albums":[],"refs":["r"]},other:{"title":"Same title","albums":[],"refs":[]}},"albums":[],"references":[{"id":"r"}]})
 atomic(p/"style.json",{"entries":{"suno:song:"+id:{"current":{"status":"draft_review","audio_measurements":{"source_sha256":"fixture"}},"history":[]},"playlist:fixture":{"current":{},"history":[]}}})
 atomic(p/"Tracks"/id/"meta.json",{"id":id});atomic(p/"Tracks"/other/"meta.json",{"id":id})
 atomic(p/"CC_Queue_fixture/work/N001/queue_state.json",{"id":id,"status":"staged_review","qc":{"charts":{"Easy":{}}}})
 d=build(p/"reg.json",p/"style.json",p,p)
 assert d["summary"]["track_presets"]==1 and d["summary"]["other_presets"]==1
 assert d["records"][other]["style"] is None and d["records"][other]["metadata"]=="identity_mismatch"
 assert len(d["records"][id]["queue_receipts"])==1
 r=plan(d,id,["style","art","chart","release"],busy=True)
 assert r["execution"]=="not dispatched" and next(t for t in r["tasks"] if t["task"]=="chart-compute")["state"]=="deferred"
 assert next(t for t in plan(d,other,["style"])["tasks"] if t["task"]=="style-review")["state"]=="blocked"
print("Knowledge exact-ID joins, ambiguous titles, missing evidence and streaming-aware planning tests passed.")
