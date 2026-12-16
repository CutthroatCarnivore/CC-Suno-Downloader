#!/usr/bin/env python3
"""Explicit feedback evidence journal. Not a trained model or automatic repair."""
import argparse,hashlib,json,math,sqlite3,uuid
from pathlib import Path
from creative_plan import read,sha
from production_tools import feedback_plan

KINDS={"generation","artwork","playtest"}
TIERS={"Beginner","Easy","Medium","Hard","Challenge"}
def validate(r,root):
    if str(uuid.UUID(r["recording_id"]))!=r["recording_id"]:raise ValueError("Canonical recording ID required")
    if r.get("kind") not in KINDS or r.get("source")!="explicit owner feedback" or not isinstance(r.get("note"),str) or not r["note"].strip():raise ValueError("Explicit feedback required")
    if r.get("decision") not in ("approved","rejected","needs_review"):raise ValueError("Decision required")
    if not isinstance(r.get("event_id"),str) or not r["event_id"].strip():raise ValueError("Stable event identity required")
    root=Path(root).resolve(strict=True);rel=Path(r["artifact"])
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:raise ValueError("Relative artifact required")
    p=root/rel
    if any(root.joinpath(*rel.parts[:i]).is_symlink() for i in range(1,len(rel.parts)+1)) or not p.is_file() or not p.resolve().is_relative_to(root):raise ValueError("Invalid artifact")
    if sha(p)!=r["artifact_sha256"]:raise ValueError("Artifact hash mismatch")
    if r["kind"]=="playtest":
        if r.get("difficulty") not in TIERS or type(r.get("measure")) is not int or r["measure"]<0 or r.get("issue") not in ("sync","footing","flow","density","positive","other"):raise ValueError("Exact chart feedback required")
    return r
def append(db,record,root):
    r=validate(record,root)
    blob=json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
    h=hashlib.sha256(blob.encode()).hexdigest();p=Path(db);p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with sqlite3.connect(p,timeout=5) as c:
        c.execute("create table if not exists feedback(event_id text primary key,digest text not null,receipt text not null)")
        c.execute("begin immediate")
        prior=c.execute("select digest from feedback where event_id=?",(r["event_id"],)).fetchone()
        if prior and prior[0]!=h:raise ValueError("Conflicting feedback event; use a new correction event")
        if not prior:c.execute("insert into feedback values(?,?,?)",(r["event_id"],h,blob))
    p.chmod(0o600)
    return {"status":"already_recorded" if prior else "recorded","digest":h}
def summarize(db):
    with sqlite3.connect(Path(db).resolve(strict=True).as_uri()+"?mode=ro",uri=True) as c:
        data=c.execute("select digest,receipt from feedback order by event_id").fetchall()
    rows=[]
    for h,b in data:
        if hashlib.sha256(b.encode()).hexdigest()!=h:raise ValueError("Feedback integrity mismatch")
        rows.append(json.loads(b))
    counts={}
    for r in rows:
        k=r["kind"];counts.setdefault(k,{});d=r["decision"];counts[k][d]=counts[k].get(d,0)+1
    # Use existing isolated review planner; do not dispatch repair from feedback.
    play=[{"source":"explicit playtest feedback","id":r["recording_id"],"difficulty":r["difficulty"],"measure":r["measure"],"kind":r["issue"],"note":r["note"],"artifact_sha256":r["artifact_sha256"]} for r in rows if r["kind"]=="playtest"]
    groups=[]
    for h in sorted({r["artifact_sha256"] for r in play}):
        groups.extend({**x,"artifact_sha256":h} for x in feedback_plan([r for r in play if r["artifact_sha256"]==h]))
    return {"events":len(rows),"decision_counts":counts,"playtest_review":groups,"automatic_learning_or_repair":"not performed","scope":"explicit historical observations; verify current artifact revision before action"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",required=True);s=p.add_subparsers(dest="action",required=True)
    a=s.add_parser("record");a.add_argument("--input",required=True);a.add_argument("--root",required=True);s.add_parser("summary")
    a=p.parse_args();print(json.dumps(append(a.db,read(a.input),a.root) if a.action=="record" else summarize(a.db),indent=2))
if __name__=="__main__":main()
