import sys,tempfile,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from calibration_snapshot import snapshot,verify_snapshot,verify_artifact
with tempfile.TemporaryDirectory() as t:
 p=Path(t);src=p/"source.db";dst=p/"snapshot.db"
 with sqlite3.connect(src) as c:c.execute("create table metrics(n int)");c.execute("insert into metrics values(1)")
 h=snapshot(src,dst);assert verify_snapshot(dst,h)
 with sqlite3.connect(src) as c:c.execute("update metrics set n=2")
 with sqlite3.connect(dst.as_uri()+"?mode=ro",uri=True) as c:assert c.execute("select n from metrics").fetchone()==(1,)
 assert verify_snapshot(dst,h)
 try:snapshot(src,dst);raise AssertionError("Overwrite allowed")
 except FileExistsError:pass
 with sqlite3.connect(dst) as c:c.execute("update metrics set n=3")
 try:verify_snapshot(dst,h);raise AssertionError("Changed snapshot accepted")
 except ValueError:pass
 f=p/"chart.ssc";f.write_text("fixture")
 from calibration_snapshot import sha
 k=sha(f);assert verify_artifact(f,k)
 f.write_text("changed")
 try:verify_artifact(f,k);raise AssertionError("Changed candidate accepted")
 except ValueError:pass
print("Frozen calibration and candidate artifact verification tests passed.")
