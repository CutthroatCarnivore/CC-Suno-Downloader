#!/usr/bin/env python3
"""Portable synthetic/authorized worker bundles for deterministic review tasks."""
import argparse,json,os,platform,sys,hashlib,shutil
from pathlib import Path
from creative_plan import atomic,sha,read
from production_tools import lyric_review,highlight_plan,take_review,rank_audit
from job_ledger import fingerprint
TASKS={"lyrics":lambda d:lyric_review(d["lyrics"],d.get("cliches",[])),"highlights":lambda d:highlight_plan(d["events"],d["duration"],d.get("limit",5)),"takes":lambda d:take_review(d["takes"]),"audit":lambda d:rank_audit(d["records"])}
def engine():
    root=Path(__file__).resolve().parent
    return {n:sha(root/n) for n in ("worker_bundle.py","production_tools.py","creative_plan.py","job_ledger.py")}
def prepare(task,data,scope):
    if task not in TASKS or scope not in ("synthetic","owner-authorized-private"):raise ValueError("Unsupported task or scope")
    return {"schema":1,"task":task,"scope":scope,"input":data,"input_sha256":fingerprint(data),"engine":engine()}
def run(job):
    if job.get("schema")!=1 or job["engine"]!=engine() or fingerprint(job["input"])!=job["input_sha256"]:raise ValueError("Worker input or engine mismatch")
    if job["scope"] not in ("synthetic","owner-authorized-private"):raise ValueError("Unapproved scope")
    r=TASKS[job["task"]](job["input"])
    return {"request_sha256":fingerprint(job),"result":r,"result_sha256":fingerprint(r),"runtime":{"platform":platform.platform(),"python":sys.version},"engine":engine()}
def verify(job,result):
    if result.get("request_sha256")!=fingerprint(job) or result.get("engine")!=job["engine"] or result.get("result_sha256")!=fingerprint(result.get("result")):return False
    return run(job)["result"]==result["result"]
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("prepare");a.add_argument("task",choices=TASKS);a.add_argument("input");a.add_argument("output");a.add_argument("--scope",required=True,choices=("synthetic","owner-authorized-private"))
    a=s.add_parser("run");a.add_argument("job");a.add_argument("output")
    a=s.add_parser("verify");a.add_argument("job");a.add_argument("result")
    a=p.parse_args()
    if a.cmd=="verify":
        ok=verify(read(a.job),read(a.result));print("verified" if ok else "rejected");return 0 if ok else 1
    d=prepare(a.task,read(a.input),a.scope) if a.cmd=="prepare" else run(read(a.job));atomic(a.output,d);print("wrote",a.output);return 0
if __name__=="__main__":raise SystemExit(main())
