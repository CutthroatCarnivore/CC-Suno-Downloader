#!/usr/bin/env python3
"""Analyze explicitly authorized local playlist audio; persistent hash-bound receipts.
No streaming API ingestion, downloader, fingerprint lookup, or automatic generation.
"""
import argparse, collections, hashlib, json, os, statistics, time, tempfile
from pathlib import Path
from creative_plan import atomic,sha,read
import local_audio_style as audio

EXT={".mp3",".wav",".flac",".m4a",".aac",".ogg",".opus",".aiff",".aif"}
def scoped_file(root,rel):
    root=Path(root).resolve(strict=True);p=Path(rel)
    if p.is_absolute() or not p.parts or ".." in p.parts:raise ValueError("Relative local file required")
    if any(root.joinpath(*p.parts[:i]).is_symlink() for i in range(1,len(p.parts)+1)):raise ValueError("Linked file not allowed")
    p=(root/p).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file() or p.suffix.lower() not in EXT:raise ValueError("Not an allowed local audio file")
    return p

def m3u(path,root):
    path=Path(path).resolve(strict=True);root=Path(root).resolve(strict=True);rows=[]
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line=line.strip()
        if not line or line.startswith("#"):continue
        if "://" in line:raise ValueError("Local audio playlists only")
        p=Path(line)
        if not p.is_absolute():p=path.parent/p
        p=p.absolute()
        if not p.is_relative_to(root):raise ValueError("Playlist member outside allowed root")
        rel=p.relative_to(root).as_posix()
        rows.append({"id":hashlib.sha256(rel.encode()).hexdigest(),"title":p.stem,"file":rel})
    return {"title":path.stem,"source":"local M3U","tracks":rows}

def stats(rows):
    done=[r["measurement"] for r in rows if r["status"]=="measured"]
    if not done:return {}
    unique={r["source_sha256"]:r for r in done};v=list(unique.values())
    return {"unique_audio_files":len(v),"analyzed_seconds":round(sum(r["duration_seconds"] for r in v),2),
      "median_low_band_energy_fraction":round(statistics.median(r["low_band_energy_fraction"] for r in v),4),
      "median_spectral_centroid_hz":round(statistics.median(r["median_spectral_centroid_hz"] for r in v),1),
      "truncated_files":sum(bool(r["analysis_truncated_at_limit"]) for r in v),
      "tempo_candidate_coverage":sum(bool(r["tempo_candidates"]) for r in v),
      "key_candidate_coverage":sum(bool(r["key_candidates"]) for r in v),
      "scope":"signal measurements only; no automatic genre, mood, arrangement, or exact tempo/key claims"}

def run(roster,root,out,max_tracks=100,max_seconds=300):
    if not roster.get("title") or not isinstance(roster.get("tracks"),list):raise ValueError("Explicit local roster required")
    if not 1<=max_tracks<=1000 or not 4<=max_seconds<=300:raise ValueError("Invalid budget")
    out=Path(out);out.mkdir(parents=True,exist_ok=True,mode=0o700)
    cache=out/"audio-cache";cache.mkdir(exist_ok=True,mode=0o700)
    import numpy,subprocess
    engine={"analyzer":sha(Path(audio.__file__)),"numpy":numpy.__version__,"ffmpeg":subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0],"max_seconds":max_seconds}
    seen=set();rows=[];hits=0;computed=0;t=time.monotonic()
    for item in roster["tracks"]:
        id=item["id"]
        if not isinstance(id,str) or not id:raise ValueError("Invalid roster ID")
        if id in seen:continue
        seen.add(id)
        r={"id":id,"title":item.get("title",id)}
        if len(rows)>=max_tracks:r["status"]="budget_hold";rows.append(r);continue
        try:
            p=scoped_file(root,item["file"]);h=sha(p)
            k=hashlib.sha256(json.dumps({"audio":h,"engine":engine},sort_keys=True).encode()).hexdigest()
            f=cache/(k+".json")
            if f.exists():
                d=read(f)
                if d["engine"]!=engine or d["measurement"]["source_sha256"]!=h:raise ValueError("Cache mismatch")
                result=d["measurement"];hits+=1
            else:
                result=audio.run(p,max_seconds)
                if result["source_sha256"]!=h:raise ValueError("Audio changed")
                atomic(f,{"engine":engine,"measurement":result});computed+=1
            r.update(status="measured",measurement=result)
        except (OSError,ValueError,KeyError,RuntimeError,subprocess.SubprocessError) as e:r.update(status="unavailable",reason=type(e).__name__)
        rows.append(r)
    report={"title":roster["title"],"scope":"authorized local audio playlist; no stream access","roster_entries":len(roster["tracks"]),"unique_ids":len(rows),"measured":sum(r["status"]=="measured" for r in rows),"cache_hits":hits,"computed":computed,"wall_seconds":round(time.monotonic()-t,3),"summary":stats(rows),"tracks":rows}
    atomic(out/"playlist-audio-report.json",report)
    lines=["# "+report["title"],"",f"Measured {report['measured']} of {report['unique_ids']} unique roster IDs. Audio measurements only; review musical interpretation.","","## Collection measurements",""]
    lines += [f"- {k}: {v}" for k,v in report["summary"].items()]
    lines += ["","## Individual recordings",""]
    for r in rows:
        lines+=["### "+r["title"],"",r["status"]]
        if r["status"]=="measured":
            v=r["measurement"]
            lines += [f"- Duration analyzed: {v['duration_seconds']} seconds","- Tempo candidates: "+", ".join(str(x["bpm"]) for x in v["tempo_candidates"]),"- Key candidates: "+", ".join(x["key"] for x in v["key_candidates"]),f"- Low-band energy: {v['low_band_energy_fraction']}"]
        lines+=[""]
    with tempfile.NamedTemporaryFile(dir=out,mode="w",encoding="utf-8",delete=False) as f:f.write("\n".join(lines));tmp=f.name
    os.chmod(tmp,0o600);os.replace(tmp,out/"PLAYLIST_AUDIO_REPORT.md")
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",required=True);g=p.add_mutually_exclusive_group(required=True);g.add_argument("--roster");g.add_argument("--m3u");p.add_argument("--out",required=True);p.add_argument("--max-tracks",type=int,default=100);p.add_argument("--max-seconds",type=int,default=300);a=p.parse_args()
    d=read(a.roster) if a.roster else m3u(a.m3u,a.root)
    r=run(d,a.root,a.out,a.max_tracks,a.max_seconds);print(json.dumps({k:v for k,v in r.items() if k!="tracks"},indent=2))
