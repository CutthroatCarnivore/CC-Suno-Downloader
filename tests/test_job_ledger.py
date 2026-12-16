import tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from job_ledger import Ledger
from provider_guard import check_suno,check_art
from creative_plan import sha
with tempfile.TemporaryDirectory() as t:
 p=Path(t);l=Ledger(p/"jobs.db")
 draft={"title":"Test","lyrics":"[End]","style":"test","exclude":"none","settings":{"max_mode":False,"weirdness":15},"create_runs":1,"publish":False}
 j=l.prepare("suno",draft,"test");id=j["id"];d=j["digest"]
 assert l.prepare("suno",draft,"test")["id"]==id
 def tr(action,actor="worker",detail=None):return l.transition(id,action,actor,d,detail)
 try:tr("begin");raise AssertionError("unapproved submission")
 except ValueError:pass
 tr("approve","owner",{"approval":"explicit"});tr("claim")
 try:tr("begin");raise AssertionError("missing provider verification")
 except ValueError:pass
 tr("begin",detail={"preflight":check_suno(draft,draft)});tr("uncertain",detail={"reason":"response lost"})
 try:tr("begin");raise AssertionError("uncertain retry allowed")
 except ValueError:pass
 tr("complete",detail={"evidence":"fixture","result_ids":["take-1","take-2"]})
 assert l.get(id)["status"]=="completed";l.close()
 assert check_suno(draft,draft)["status"]=="verified"
 assert check_suno(draft,{**draft,"settings":{"max_mode":0,"weirdness":15}})["status"]=="blocked"
 f=p/"ref.jpg";f.write_bytes(b"fixture");b={"files":[{"file":f.name,"sha256":sha(f)}]}
 assert check_art(b,p,{"provider":"fixture","evidence":"fixture","attached_sha256":[sha(f)]})["status"]=="verified"
 assert check_art(b,p,{"provider":"fixture","evidence":"fixture","attached_sha256":[]})["status"]=="blocked"
print("Job ledger and provider guard tests passed.")
