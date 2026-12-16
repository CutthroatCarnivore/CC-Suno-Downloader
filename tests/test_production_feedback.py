import sys,tempfile,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from production_feedback import append,summarize
from creative_plan import sha
with tempfile.TemporaryDirectory() as t:
 p=Path(t);f=p/"chart.ssc";f.write_text("synthetic chart")
 r={"event_id":"fixture-1","recording_id":str(uuid.UUID(int=1)),"kind":"playtest","source":"explicit owner feedback","note":"fixture timing issue","decision":"needs_review","artifact":"chart.ssc","artifact_sha256":sha(f),"difficulty":"Hard","measure":3,"issue":"sync"}
 assert append(p/"db",r,p)["status"]=="recorded"
 assert append(p/"db",r,p)["status"]=="already_recorded"
 try:append(p/"db",{**r,"note":"changed"},p);raise AssertionError("Conflicting update accepted")
 except ValueError:pass
 s=summarize(p/"db");assert s["events"]==1 and s["playtest_review"][0]["action"]=="review timing first"
 f.write_text("changed")
 try:append(p/"db",{**r,"event_id":"fixture-2"},p);raise AssertionError("Stale source accepted")
 except ValueError:pass
print("Explicit feedback journal, artifact integrity, idempotence and playtest review tests passed.")
