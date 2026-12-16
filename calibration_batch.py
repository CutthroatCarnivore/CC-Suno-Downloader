"""Reusable explicit calibration batch; pinned bytes, not an automatic latest-data cache."""
import argparse,json,os,sqlite3,stat,time
from pathlib import Path
from calibration_snapshot import sha,verify_snapshot

def create(source,root,deadline=60):
    source=Path(source).resolve(strict=True)
    root=Path(root)
    if not 1<=deadline<=600:raise ValueError("Invalid snapshot budget")
    root.mkdir(mode=0o700,parents=False,exist_ok=False)
    db=root/"calibration.db";start=time.monotonic()
    def progress(status,remaining,total):
        if time.monotonic()-start>deadline:raise TimeoutError("Calibration backup deadline")
    with sqlite3.connect(source.as_uri()+"?mode=ro",uri=True,timeout=5) as src:
        with sqlite3.connect(db,timeout=5) as dst:
            src.backup(dst,pages=256,progress=progress,sleep=.05)
    db.chmod(0o400)
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as c:
        if c.execute("pragma quick_check").fetchall()!=[("ok",)]:raise ValueError("Calibration integrity failed")
    digest=sha(db)
    record={"schema":1,"sha256":digest,"bytes":db.stat().st_size,"created_at":time.time(),"elapsed_seconds":round(time.monotonic()-start,3),"scope":"explicit frozen batch; no claim of latest calibration on reuse"}
    p=root/"receipt.json"
    with p.open("x") as f:json.dump(record,f,indent=2)
    p.chmod(0o400)
    return record

def open_batch(root):
    root=Path(root)
    s=root.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:raise ValueError("Private batch directory required")
    db=root/"calibration.db";p=root/"receipt.json"
    for f in (db,p):
        s=f.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o222:raise ValueError("Read-only regular batch artifact required")
    d=json.loads(p.read_text())
    if d.get("schema")!=1 or db.stat().st_size!=d["bytes"]:raise ValueError("Invalid batch receipt")
    verify_snapshot(db,d["sha256"])
    return db,d["sha256"]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="action",required=True)
    a=s.add_parser("create");a.add_argument("source");a.add_argument("root");a.add_argument("--deadline",type=int,default=60)
    a=s.add_parser("verify");a.add_argument("root")
    a=p.parse_args()
    if a.action=="create":print(json.dumps(create(a.source,a.root,a.deadline),indent=2))
    else:
        db,h=open_batch(a.root);print(json.dumps({"verified":True,"sha256":h}))
