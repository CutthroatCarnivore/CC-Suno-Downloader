#!/usr/bin/env python3
"""Read-only exact-ID knowledge index and dependency-aware review plan.
No provider execution, live chart installation, or fuzzy identity joins."""
import argparse,collections,hashlib,json,sqlite3,time,uuid
from pathlib import Path
from creative_plan import atomic,read,sha

def exact(s):
    try:return isinstance(s,str) and str(uuid.UUID(s))==s
    except (ValueError,AttributeError):return False

def build(registry,styles,catalog,queues,scorecard=None,ledger=None):
    reg=read(registry);db=read(styles);root=Path(catalog)
    records={};unlinked=[]
    refs={x["id"]:x for x in reg["references"]}
    albums={a["id"]:a for a in reg["albums"]}
    for id,t in reg["tracks"].items():
        if not exact(id):raise ValueError("Invalid recording registry ID")
        links=[x for x in t.get("refs",[]) if x in refs]
        d=root/"Tracks"/id
        p=d/"meta.json";metadata="missing"
        if p.is_file():
            try:metadata="exact_cached" if read(p).get("id")==id else "identity_mismatch"
            except (ValueError,OSError):metadata="unreadable"
        records[id]={"title":t["title"],"albums":[a for a in t.get("albums",[]) if a in albums],
          "reference_ids":links,"metadata":metadata,"local_assets":{n:(d/n).is_file() for n in ("original.mp3","lyrics.lrc","cover.jpeg")},
          "style":None,"queue_receipts":[]}
    for k,e in db["entries"].items():
        p=e["current"];id=k.removeprefix("suno:song:")
        if id not in records or k!="suno:song:"+id:
            unlinked.append({"id":k,"kind":"other_reference_or_collection"});continue
        fields=("audio_measurements","detailed_audio_features","semantic_suggestions","independent_beat_estimate")
        records[id]["style"]={"id":k,"revision":len(e["history"])+1,"status":p.get("status"),"evidence_fields":[f for f in fields if f in p],"source_sha256":p.get("audio_measurements",{}).get("source_sha256"),"preset_sha256":hashlib.sha256(json.dumps(p,sort_keys=True,ensure_ascii=False).encode()).hexdigest()}
    bad=[]
    for path in sorted(Path(queues).glob("CC_Queue_*/work/*/queue_state.json")):
        try:
            q=read(path);id=q["id"]
            if id not in records:continue
            qc=q.get("qc") or {}
            records[id]["queue_receipts"].append({"job":path.parents[2].name,"status":q.get("status"),"receipt_sha256":sha(path),"ssc_sha256":qc.get("ssc_sha256"),"native_footing_clean":qc.get("native_footing_clean"),"difficulty_count":len(qc.get("charts",{}))})
        except (ValueError,OSError,KeyError):bad.append(str(path))
    counts={}
    for key,path,sql in (("active_chart_records",scorecard,"select count(*) from charts where active=1 and kind='cc'"),("ledger_jobs",ledger,"select count(*) from jobs")):
        if path is not None:
            try:
                with sqlite3.connect(Path(path).resolve(strict=True).as_uri()+"?mode=ro",uri=True,timeout=2) as c:counts[key]=c.execute(sql).fetchone()[0]
            except (OSError,sqlite3.Error):counts[key]=None
    summary={"recordings":len(records),"albums":len(albums),"references":len(refs),"track_presets":sum(r["style"] is not None for r in records.values()),"other_presets":len(unlinked),"local_mp3":sum(r["local_assets"]["original.mp3"] for r in records.values()),"semantic_presets":sum(bool(r["style"] and "semantic_suggestions" in r["style"]["evidence_fields"]) for r in records.values()),"linked_queue_recordings":sum(bool(r["queue_receipts"]) for r in records.values()),**counts}
    return {"schema":1,"scope":"cached exact-ID knowledge index; file existence is not current source verification; active Scorecard totals not fuzzy-joined","source_hashes":{"registry":sha(registry),"styles":sha(styles)},"summary":summary,"records":records,"other_presets":unlinked,"unreadable_queue_receipts":bad}

def plan(index,id,goals,*,busy=False,private_worker=False):
    r=index["records"].get(id)
    if r is None:raise ValueError("Unknown exact recording ID")
    allowed={"style","art","chart","release","review"}
    if not goals or not set(goals)<=allowed:raise ValueError("Unknown goal")
    tasks=[]
    def add(name,state,depends,reason):
        tasks.append({"task":name,"state":state,"depends_on":depends,"reason":reason})
    add("source-review","review_ready",[],"Confirm current source identity, membership and asset hashes; cached index is not live verification.")
    if "style" in goals:
        add("style-review","review_ready" if r["style"] else "blocked",["source-review"],"Reuse existing preset and measured evidence." if r["style"] else "Independent musical observations required.")
    if "art" in goals:
        add("art-handoff","review_ready" if r["reference_ids"] else "blocked",["source-review"],"Use existing visual style plan; actual provider attachment and approval required.")
    if "chart" in goals:
        add("chart-review","review_ready" if r["queue_receipts"] else "blocked",["source-review"],"Reuse existing isolated candidate receipts; no installation." if r["queue_receipts"] else "No exact-ID queue receipt; initialize existing queue after source verification.")
        add("chart-compute","deferred" if busy and not private_worker else "approval_required",["chart-review"],"Local game/stream active; private worker not verified." if busy and not private_worker else "Existing production queue, locks and independent QC required.")
    if "release" in goals:
        add("release-review","approval_required",["source-review"]+[x["task"] for x in tasks if x["task"] in ("style-review","art-handoff","chart-review")],"Existing release_bundle validation, rights and approved assets required.")
    if "review" in goals:add("review","review_ready",["source-review"],"Review evidence and gaps; no external actions.")
    return {"recording_id":id,"goals":sorted(set(goals)),"tasks":tasks,"execution":"not dispatched","index_sources":index["source_hashes"]}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("index")
    for k in ("registry","styles","catalog","queues","out"):a.add_argument("--"+k,required=True)
    a.add_argument("--scorecard");a.add_argument("--ledger")
    a=sub.add_parser("plan");a.add_argument("--index",required=True);a.add_argument("--id",required=True);a.add_argument("--goals",nargs="+",required=True);a.add_argument("--busy",action="store_true");a.add_argument("--out",required=True)
    x=p.parse_args()
    if x.cmd=="index":
        d=build(x.registry,x.styles,x.catalog,x.queues,x.scorecard,x.ledger);atomic(x.out,d);print(json.dumps(d["summary"],indent=2))
    else:
        d=plan(read(x.index),x.id,x.goals,busy=x.busy);atomic(x.out,d);print(json.dumps(d,indent=2))
if __name__=="__main__":main()
