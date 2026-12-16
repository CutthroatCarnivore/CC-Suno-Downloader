import tempfile,sqlite3,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from calibration_batch import create,open_batch
with tempfile.TemporaryDirectory() as t:
    p=Path(t);src=p/"source.db"
    with sqlite3.connect(src) as c:c.execute("create table x(n)");c.execute("insert into x values(1)")
    r=create(src,p/"batch");db,h=open_batch(p/"batch");assert h==r["sha256"]
    with sqlite3.connect(src) as c:c.execute("update x set n=2")
    with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as c:assert c.execute("select n from x").fetchone()==(1,)
    assert open_batch(p/"batch")[1]==h
    db.chmod(0o600)
    try:open_batch(p/"batch");raise AssertionError("Writable batch accepted")
    except ValueError:pass
    db.write_bytes(b"changed");db.chmod(0o400)
    try:open_batch(p/"batch");raise AssertionError("Changed batch accepted")
    except ValueError:pass
print("Frozen batch reuse, source change isolation and tamper rejection tests passed.")
