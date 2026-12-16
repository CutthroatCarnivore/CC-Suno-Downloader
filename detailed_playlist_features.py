#!/usr/bin/env python3
"""Bounded detailed features for a local roster, with exact source and engine reuse."""
import argparse,json,time,subprocess
from pathlib import Path
from creative_plan import atomic,read,sha
from local_playlist_audio import scoped_file
from music_feature_reference import run,engine
import music_feature_reference as upstream

def batch(root,roster,out,seconds=30,max_tracks=100):
    if not 8<=seconds<=60 or not 1<=max_tracks<=1000:raise ValueError("Invalid budget")
    out=Path(out);out.mkdir(parents=True,exist_ok=True,mode=0o700)
    e=engine();identity={"engine":e,"wrapper":sha(Path(upstream.__file__)),"seconds":seconds,"sample_policy":"center-v1","ffmpeg":subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0]}
    seen=set();rows=[];hits=0;computed=0;start=time.monotonic()
    for item in roster["tracks"]:
        id=item["id"]
        if not isinstance(id,str) or not id:raise ValueError("Invalid roster ID")
        if id in seen:continue
        seen.add(id)
        row={"id":id,"title":item.get("title",id)}
        if len(rows)>=max_tracks:row["status"]="budget_hold";rows.append(row);continue
        try:
            p=scoped_file(root,item["file"]);h=sha(p)
            import hashlib
            key=hashlib.sha256(json.dumps({"audio":h,"identity":identity},sort_keys=True).encode()).hexdigest()
            cache=out/(key+".json")
            if cache.exists():
                d=read(cache)
                if d["identity"]!=identity or d["receipt"]["source_sha256"]!=h:raise ValueError("Cache mismatch")
                receipt=d["receipt"];hits+=1
            else:
                receipt=run(p,seconds)
                if receipt["source_sha256"]!=h or receipt["engine"]!=e:raise ValueError("Inputs changed")
                atomic(cache,{"identity":identity,"receipt":receipt});computed+=1
            row.update(status="measured",receipt=receipt)
        except (OSError,ValueError,RuntimeError,KeyError,subprocess.SubprocessError) as ex:row.update(status="unavailable",reason=type(ex).__name__)
        rows.append(row)
    report={"scope":"authorized local center excerpts only; no semantic classifier","title":roster["title"],"unique_ids":len(rows),"measured":sum(r["status"]=="measured" for r in rows),"cache_hits":hits,"computed":computed,"wall_seconds":round(time.monotonic()-start,3),"rows":rows}
    atomic(out/"detailed-playlist-report.json",report)
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","roster","out"):p.add_argument("--"+k,required=True)
    p.add_argument("--seconds",type=int,default=30);p.add_argument("--max-tracks",type=int,default=100);a=p.parse_args()
    r=batch(a.root,read(a.roster),a.out,a.seconds,a.max_tracks)
    print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
