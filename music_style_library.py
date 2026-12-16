#!/usr/bin/env python3
"""Evidence-grounded music reference presets and revisioned private Markdown library."""
import argparse, datetime, fcntl, hashlib, json, math, os, re, tempfile
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from creative_plan import atomic,read,norm

def source_id(url):
    u=urlsplit(url);h=(u.hostname or "").lower();parts=u.path.strip("/").split("/")
    if u.scheme!="https" or u.username or u.password:raise ValueError("Use an HTTPS reference URL")
    if h in ("open.spotify.com",):
        for k in ("track","album","playlist"):
            if k in parts:
                i=parts.index(k)
                if i+1<len(parts) and re.fullmatch(r"[A-Za-z0-9]{22}",parts[i+1]):return ("spotify",k,parts[i+1])
    if h in ("youtube.com","www.youtube.com","music.youtube.com","youtu.be"):
        q=parse_qs(u.query)
        if q.get("list") and re.fullmatch(r"[A-Za-z0-9_-]{8,100}",q["list"][0]):return ("youtube","playlist",q["list"][0])
        v=parts[0] if h=="youtu.be" else (q.get("v") or [parts[-1]])[0]
        if re.fullmatch(r"[A-Za-z0-9_-]{11}",v):return ("youtube","track",v)
    if h in ("suno.com","www.suno.com") and len(parts)==2 and parts[0] in ("song","album","playlist","s"):
        return ("suno",parts[0],parts[1])
    # Generic authorized metadata/exports are supported, not automatic universal retrieval.
    return ("external","reference",hashlib.sha256(url.encode()).hexdigest()[:32])

FIELDS=("genre","rhythm","instrumentation","vocals","arrangement","production","mood")
def analyze(record,profile):
    platform,kind,sid=source_id(record["url"])
    evidence=record.get("evidence",[])
    if not evidence or any(not isinstance(x,dict) or not x.get("source") or x.get("method") not in ("metadata","audio_measurement","listening","user_description","cached_analysis") for x in evidence):raise ValueError("Explicit analysis provenance required")
    if not record.get("title"):raise ValueError("Title required")
    observed=record.get("observations",{})
    fragments=[]
    for k in FIELDS:
        v=observed.get(k)
        if v:
            if not isinstance(v,str):raise ValueError("Observation must be text")
            fragments.append(v.strip())
    if not fragments:raise ValueError("No musical observations; metadata alone may be insufficient")
    bpm=observed.get("bpm")
    if bpm is not None and (type(bpm) not in (int,float) or not math.isfinite(bpm) or not 40<=bpm<=300):raise ValueError("Invalid tempo")
    if bpm is not None:fragments.insert(0,f"{bpm:g} BPM")
    if observed.get("key"):fragments.append("key "+observed["key"])
    style="; ".join(dict.fromkeys(fragments))
    if len(style)>1000:raise ValueError("Condense style to 1000 characters; no silent truncation")
    exclude=record.get("exclude",[])
    if not isinstance(exclude,list) or any(not isinstance(x,str) or not x.strip() for x in exclude):raise ValueError("Explicit exclusion list")
    if any(norm(x) in ("male vocals","vocals") for x in exclude) and profile.get("vocal_gender","").lower()=="male":raise ValueError("Exclusion contradicts voice")
    required=("voice","weirdness","style_influence","audio_influence","variety","vocal_gender","personalize","max_mode","duration")
    settings={k:profile[k] for k in required}
    for k in ("weirdness","style_influence","audio_influence","variety"):
        if type(settings[k]) is not int or not 0<=settings[k]<=100:raise ValueError("Invalid setting")
    for k in ("personalize","max_mode"):
        if type(settings[k]) is not bool:raise ValueError("Invalid toggle")
    if not isinstance(settings["voice"],str) or not settings["voice"].strip() or not re.fullmatch(r"[1-9]\d?:[0-5]\d",settings["duration"]):raise ValueError("Invalid voice/duration")
    return {"id":":".join((platform,kind,sid)),"source":record["url"],"title":record["title"],"evidence":evidence,"observations":observed,"style":style,"exclude":", ".join(dict.fromkeys(exclude)),"settings":settings,"status":"draft_review","audio_verified":any(x["method"] in ("audio_measurement","listening") for x in evidence),"submission":"not performed"}

def clusters(records,profile):
    groups={}
    for r in records:
        p=analyze(r,profile);g=norm(p["observations"].get("genre","unclassified"));groups.setdefault(g,{})[p["id"]]=p
    return [{"genre":g,"count":len(v),"presets":list(v.values()),"summary_status":"review_common_features; do not average incompatible arrangements"} for g,v in sorted(groups.items(),key=lambda x:(-len(x[1]),x[0]))]

def render(db):
    lines=["# Master Suno Style Library","","Private working presets — review evidence before generation. No automatic submissions.",""]
    for k,e in sorted(db["entries"].items(),key=lambda x:x[1]["current"]["title"].casefold()):
        p=e["current"];lines+=["## "+p["title"],"",f"Source: {p['source']}",f"Revision: {len(e['history'])+1} | Audio evidence: {p['audio_verified']} | Status: {p.get('status','review_required')}","","**Style**","",p["style"],"","**Exclude styles**","",p["exclude"] or "(Not yet specified)","","**Advanced settings**",""]
        lines += [f"- {k}: {v}" for k,v in p["settings"].items()]
        lines += ["","**Evidence**",""]+[f"- {x['method']}: {x['source']}" for x in p["evidence"]]+[""]
        if p.get("condensation"):
            lines += ["**Condensation review required**","", "Full source production prompt:", "",p["condensation"]["original"],"", "Omitted clauses:",""]+["- "+x for x in p["condensation"]["omitted"]]+[""]
        if p.get("audio_measurements"):
            v=p["audio_measurements"]
            lines += ["**Local audio measurements — estimates, not approved BPM or key**","", "Tempo candidates: "+", ".join(str(x["bpm"]) for x in v["tempo_candidates"]), "Key candidates: "+", ".join(x["key"] for x in v["key_candidates"]), ""]

        if p.get("detailed_audio_features"):
            v=p["detailed_audio_features"];f=v["features"]
            lines += ["**Detailed local excerpt features — not confirmed musical labels**","",f"Excerpt: {v['sample_seconds']} s at {v['sample_start_seconds']} s. Estimated tempo: {f['bpm']} BPM; key candidate: {f['key']} {f['mode']}. Onsets/s: {f['onset_density']}. Excerpt energy trend: {f['energy']['energy_curve']}.",""]
        if p.get("independent_beat_estimate"):
            v=p["independent_beat_estimate"]
            lines += ["**Independent full-file beat estimate**","",f"{v['tempo_estimate']} BPM; {v['beat_count']} detected beats. Review disagreement among estimators before choosing tempo.",""]
        if p.get("semantic_suggestions"):
            v=p["semantic_suggestions"]
            lines += ["**Local model suggestions — relative rankings, not verified labels**",""]+[f"- {k}: "+", ".join(x["label"] for x in xs) for k,xs in v["suggestions"].items()]+[""]
        if p.get("playlist_proposals"):
            v=p["playlist_proposals"]
            lines += ["**Playlist review report**","",v["scope"],"",v["report"],""]
    return "\n".join(lines)+"\n"

def update(root,presets):
    root=Path(root);root.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (root/".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        path=root/"style_registry.json";db=read(path) if path.exists() else {"schema":1,"entries":{}}
        changed=0
        for p in presets:
            prev=db["entries"].get(p["id"])
            if prev and prev["current"]==p:continue
            history=prev["history"]+[prev["current"]] if prev else []
            db["entries"][p["id"]]={"current":p,"history":history};changed+=1
        atomic(path,db)
        with tempfile.NamedTemporaryFile(dir=root,mode="w",encoding="utf-8",delete=False) as f:
            f.write(render(db));name=f.name
        os.chmod(name,0o600);os.replace(name,root/"MASTER_STYLE_LIBRARY.md")
        return {"entries":len(db["entries"]),"changed":changed,"path":str(root/"MASTER_STYLE_LIBRARY.md")}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--input",required=True);p.add_argument("--profile",required=True);p.add_argument("--library",required=True);a=p.parse_args()
    d=read(a.input);profile=read(a.profile);rows=d if isinstance(d,list) else [d]
    print(json.dumps(update(a.library,[analyze(r,profile) for r in rows]),indent=2))
if __name__=="__main__":main()
