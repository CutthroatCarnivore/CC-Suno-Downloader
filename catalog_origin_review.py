"""Resolve chart repair review groups by explicit simfile origin; read-only, never dispatch."""
import argparse,collections,hashlib,json,re,uuid,time
from pathlib import Path
from creative_plan import read,atomic,sha
ORIGIN=re.compile(r"(?im)^\s*#ORIGIN:([^;]*);")
UUID=r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"
def inside(root,*parts):
    p=root
    for part in parts:
        if not isinstance(part,str) or not part or part in (".","..") or Path(part).name!=part or "\x00" in part:raise ValueError("Invalid path component")
        p=p/part
    p=p.resolve(strict=True)
    if not p.is_relative_to(root):raise ValueError("Escaping path")
    return p
def resolve(group,root,catalog):
    row={"pack":group["pack"],"song":group["song"],"chart_keys":group["chart_keys"],"lowest_score":group["lowest_score"],"actions":dict(collections.Counter(x["action"] for x in group["records"]))}
    def result(status,**extra):return {**row,"status":status,**extra}
    try:folder=inside(root,group["pack"],group["song"])
    except (OSError,ValueError):return result("path_unavailable")
    try:
        files=sorted(p for p in folder.iterdir() if p.suffix.lower() in (".ssc",".sm"))
        if len(files)!=1:return result("ambiguous_or_missing_simfile",simfile_count=len(files))
        p=inside(folder,files[0].name)
        if not p.is_file() or p.stat().st_size>16*1024*1024:return result("unreadable_simfile")
        raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest()
        header=re.split(r"(?im)^\s*#(?:NOTEDATA|NOTES):",raw.decode("utf-8-sig"),maxsplit=1)[0]
    except (OSError,ValueError,UnicodeError):return result("unreadable_simfile")
    origin=ORIGIN.findall(header)
    file_fields={"simfile":p.name,"simfile_sha256":digest}
    if len(origin)!=1:return result("missing_origin" if not origin else "ambiguous_origin",**file_fields)
    m=re.fullmatch(r"https://suno[.]com/song/("+UUID+r")",origin[0].strip())
    if not m:return result("unsupported_origin",**file_fields)
    id=m[1]
    try:
        d=inside(catalog,"Tracks",id);meta=read(inside(d,"meta.json"))
        if meta.get("id")!=id:return result("catalog_identity_mismatch",recording_id=id,**file_fields)
        assets={n:(d/n).is_file() and not (d/n).is_symlink() for n in ("original.mp3","lyrics.lrc","cover.jpeg")}
        return result("explicit_origin_catalog_match",recording_id=id,asset_presence=assets,**file_fields)
    except (OSError,ValueError,AttributeError):return result("catalog_metadata_unavailable",recording_id=id,**file_fields)
def build(report,root,catalog):
    root=Path(root).resolve(strict=True);catalog=Path(catalog).resolve(strict=True)
    t=time.monotonic();rows=[];seen=set()
    for g in report["groups"]:
        k=(g["pack"],g["song"])
        if k in seen:raise ValueError("Duplicate repair group")
        seen.add(k);rows.append(resolve(g,root,catalog))
    return {"scope":"explicit local simfile origin and cached catalog metadata only; no fresh measurement, audio identity verification, staging or dispatch","groups":rows,"counts":dict(collections.Counter(x["status"] for x in rows)),"elapsed_seconds":round(time.monotonic()-t,3)}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("report");p.add_argument("--root",required=True);p.add_argument("--catalog",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    d=build(read(a.report),a.root,a.catalog);d["priority_sha256"]=sha(a.report);atomic(a.out,d);print(json.dumps({"counts":d["counts"],"elapsed_seconds":d["elapsed_seconds"]},indent=2))
