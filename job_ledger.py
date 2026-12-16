#!/usr/bin/env python3
"""Local job ledger with immutable request identity and explicit execution receipts."""
import argparse,hashlib,json,sqlite3,time,uuid
from pathlib import Path

KINDS={"art","suno","cloud","distribution","release","local-review"}
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def fingerprint(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
class Ledger:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.db=sqlite3.connect(self.path,timeout=10,isolation_level=None)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA busy_timeout=10000")
        self.db.executescript("""CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,kind TEXT NOT NULL,request TEXT NOT NULL,digest TEXT NOT NULL,status TEXT NOT NULL,worker TEXT,receipt TEXT,updated REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,job TEXT NOT NULL,event TEXT NOT NULL,actor TEXT NOT NULL,detail TEXT NOT NULL,at REAL NOT NULL);""")
        self.path.chmod(0o600)
    def close(self):self.db.close()
    def get(self,id):
        r=self.db.execute("SELECT * FROM jobs WHERE id=?",(id,)).fetchone()
        if not r:raise ValueError("Unknown job")
        d=dict(r);d["request"]=json.loads(d["request"]);d["receipt"]=json.loads(d["receipt"]) if d["receipt"] else None
        if fingerprint(d["request"])!=d["digest"]:raise ValueError("Request integrity mismatch")
        return d
    def event(self,id,event,actor,detail):
        if not actor.strip():raise ValueError("Actor required")
        self.db.execute("INSERT INTO events(job,event,actor,detail,at) VALUES(?,?,?,?,?)",(id,event,actor,canonical(detail),time.time()))
    def prepare(self,kind,request,actor):
        if kind not in KINDS or not isinstance(request,dict):raise ValueError("Invalid job")
        digest=fingerprint(request);id=hashlib.sha256((kind+":"+digest).encode()).hexdigest()[:32]
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            r=self.db.execute("SELECT id FROM jobs WHERE id=?",(id,)).fetchone()
            if not r:
                self.db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)",(id,kind,canonical(request),digest,"draft",None,None,time.time()))
                self.event(id,"prepared",actor,{})
        return self.get(id)
    def transition(self,id,action,actor,expected,detail=None):
        detail=detail or {}
        if not actor.strip():raise ValueError("Actor required")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            r=self.get(id)
            if r["digest"]!=expected:raise ValueError("Request changed")
            old=r["status"];worker=r["worker"];receipt=r["receipt"]
            if action=="approve" and old=="draft":
                if detail.get("approval")!="explicit":raise ValueError("Explicit scoped approval required")
                new="approved"
            elif action=="claim" and old=="approved":
                new="claimed";worker=actor
            elif action=="begin" and old=="claimed" and worker==actor:
                if r["kind"] in ("art","suno"):
                    proof=detail.get("preflight",{})
                    if proof.get("status")!="verified" or proof.get("request_digest")!=r["digest"]:
                        raise ValueError("Verified exact-request provider preflight required")
                new="submitting" # durable barrier BEFORE any external call
            elif action=="complete" and old in ("submitting","uncertain") and worker==actor:
                if not detail.get("evidence") or not detail.get("result_ids"):raise ValueError("Verified evidence and result IDs required")
                new="completed";receipt=detail
            elif action=="uncertain" and old=="submitting" and worker==actor:
                new="uncertain";receipt=detail
            elif action=="cancel" and old in ("draft","approved"):
                new="cancelled"
            elif action=="release" and old=="claimed" and worker==actor:
                new="approved";worker=None
            else:raise ValueError("Invalid transition: "+old+" -> "+action)
            self.db.execute("UPDATE jobs SET status=?,worker=?,receipt=?,updated=? WHERE id=?",(new,worker,canonical(receipt) if receipt else None,time.time(),id))
            self.event(id,action,actor,detail)
        return self.get(id)
    def list(self):
        return [dict(x) for x in self.db.execute("SELECT id,kind,digest,status,worker,updated FROM jobs ORDER BY updated DESC")]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",required=True);s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("prepare");a.add_argument("kind",choices=sorted(KINDS));a.add_argument("request");a.add_argument("--actor",required=True)
    a=s.add_parser("transition");a.add_argument("id");a.add_argument("action");a.add_argument("--actor",required=True);a.add_argument("--digest",required=True);a.add_argument("--detail")
    a=s.add_parser("get");a.add_argument("id");s.add_parser("list")
    a=p.parse_args();l=Ledger(a.db)
    try:
        if a.cmd=="prepare":r=l.prepare(a.kind,json.loads(Path(a.request).read_text()),a.actor)
        elif a.cmd=="transition":r=l.transition(a.id,a.action,a.actor,a.digest,json.loads(Path(a.detail).read_text()) if a.detail else {})
        elif a.cmd=="get":r=l.get(a.id)
        else:r=l.list()
        print(json.dumps(r,ensure_ascii=False,indent=2))
    finally:l.close()
if __name__=="__main__":main()
