"""Read exact-ID cached Suno metadata and collection rosters; no network or provider writes."""
import argparse,json,re
from pathlib import Path
from creative_plan import read,atomic,exact_id
import os,tempfile
from music_style_library import source_id,analyze,update,clusters
def cached_track(root,id):
    exact_id(id)
    p=Path(root)/"Tracks"/id/"meta.json";m=read(p)
    if m.get("id")!=id:raise ValueError("Recording ID mismatch")
    meta=m.get("metadata") or {}
    tags=meta.get("tags") or m.get("display_tags")
    if not isinstance(tags,str) or not tags.strip():raise ValueError("Cached style tags unavailable")
    exclude=meta.get("negative_tags") or ""
    if not isinstance(exclude,str):exclude=""
    return {"url":"https://suno.com/song/"+id,"title":m["title"],"evidence":[{"source":"cached Suno exact-ID metadata; original requested production style, not a listening measurement","method":"metadata"}],"observations":{"genre":m.get("display_tags") or "unclassified","production":tags},"exclude":[x.strip() for x in exclude.split(",") if x.strip()]}
def collection(root,kind,id):
    exact_id(id)
    path=Path(root)/("Albums" if kind=="album" else "Playlists")/id/("album.json" if kind=="album" else "playlist.json")
    d=read(path)
    if d.get("id")!=id:raise ValueError("Collection ID mismatch")
    ids=list(dict.fromkeys(x["id"] for x in d["tracks"]))
    if not ids:raise ValueError("Empty roster")
    return {"id":id,"title":d.get("name") or d.get("title"),"ids":ids,"scope":"cached roster; refresh live before using as current"}
def ingest(root,url,profile,library):
    service,kind,id=source_id(url)
    if service!="suno" or kind not in ("song","album","playlist"):raise ValueError("Resolve exact Suno URL or supply an authorized analysis import")
    rows=[];missing=[]
    roster=collection(root,kind,id) if kind!="song" else {"ids":[id],"title":None}
    for sid in roster["ids"]:
        try:rows.append(cached_track(root,sid))
        except (ValueError,FileNotFoundError,KeyError) as e:missing.append({"id":sid,"reason":type(e).__name__})
    if not rows:raise ValueError("No usable cached style evidence")
    # Reject incompatible or oversized prompts individually; preserve evidence and missing coverage.
    presets=[];accepted=[]
    for r in rows:
        try:presets.append(analyze(r,profile));accepted.append(r)
        except (ValueError,KeyError,TypeError) as e:missing.append({"id":source_id(r["url"])[2],"reason":str(e)})
    if not presets:raise ValueError("No usable preset")
    report=update(library,presets)
    report.update(source=url,roster_count=len(roster["ids"]),analyzed_count=len(presets),missing=missing,coverage="metadata only; no listening or measured audio",collection_title=roster["title"])
    if kind!="song":
        groups=clusters(accepted,profile)
        summaries=[]
        for g in groups:
            common=sorted(set.intersection(*(set(p["style"].split("; ")) for p in g["presets"])))
            summaries.append({"genre":g["genre"],"count":g["count"],"common_style_fragments":common,"representative_preset_id":g["presets"][0]["id"],"review_required":True})
        report["clusters"]=summaries
        p=Path(library)/"collections";p.mkdir(exist_ok=True)
        atomic(p/(id+".json"),report)
        lines=["# "+str(roster["title"] or id),"","Cached collection; metadata only. Review each cluster and confirm current roster before generation.","",f"Coverage: {len(presets)}/{len(roster['ids'])} recordings.",""]
        for g in groups:
            exemplar=g["presets"][0]
            lines+=["## "+g["genre"],"",f"{g['count']} unique recordings; representative draft, not a measured playlist average.","","**Style**","",exemplar["style"],"","**Exclude styles**","",exemplar["exclude"] or "(review exclusions)","","**Advanced settings**",""]
            lines += [f"- {k}: {v}" for k,v in exemplar["settings"].items()]
            lines += ["","Source preset: "+exemplar["id"],""]
        with tempfile.NamedTemporaryFile(dir=p,mode="w",encoding="utf-8",delete=False) as f:
            f.write("\n".join(lines)+"\n");tmp=f.name
        os.chmod(tmp,0o600);os.replace(tmp,p/(id+".md"))
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("catalog","url","profile","library"):p.add_argument("--"+k,required=True)
    a=p.parse_args();r=ingest(a.catalog,a.url,read(a.profile),a.library)
    print(json.dumps({k:v for k,v in r.items() if k not in ("missing","clusters")} | {"missing_count":len(r["missing"]),"cluster_count":len(r.get("clusters",[]))},indent=2))
if __name__=="__main__":main()
