import tempfile,sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scoped_worker_manifest import manifest,verify,prepare
with tempfile.TemporaryDirectory() as t:
 p=Path(t);src=p/"source";src.mkdir();(src/"audio").write_bytes(b"synthetic");(src/"cfg").write_text("fixture")
 m=manifest(src,["audio","cfg"],{"recording_id":"fixture","purpose":"synthetic test"})
 assert verify(src,m,True)
 assert prepare(src,m,p/"dest")["status"]=="local_scope_verified"
 assert verify(p/"dest",m,True)
 (p/"dest"/"extra").write_text("unexpected")
 try:verify(p/"dest",m,True);raise AssertionError("Extra accepted")
 except ValueError:pass
 (src/"audio").write_bytes(b"changed")
 try:verify(src,m);raise AssertionError("Changed input accepted")
 except ValueError:pass
 (src/"link").symlink_to(p/"dest"/"cfg")
 for names in (["link"],["../dest/cfg"],["cfg","cfg"]):
  try:manifest(src,names,m["scope"]);raise AssertionError("Invalid scope accepted")
  except ValueError:pass
print("Scoped worker manifest, integrity and isolation tests passed.")
