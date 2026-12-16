#!/usr/bin/env python3
"""Portable reference-aware art and Suno draft preparation. Never submits generation."""
import argparse, hashlib, json, os, re, tempfile, unicodedata, uuid
from pathlib import Path

def read(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def norm(s): return " ".join(unicodedata.normalize("NFKC",s).casefold().split())
def atomic(p,d):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,mode="w",delete=False,encoding="utf-8") as f:
        tmp=Path(f.name);json.dump(d,f,ensure_ascii=False,indent=2);f.write("\n")
    os.chmod(tmp,0o600);os.replace(tmp,p)
def exact_id(s):
    if str(uuid.UUID(s))!=s:raise ValueError("Expected canonical recording UUID")
    return s
def verified_ref(reg,ref,root):
    p=Path(ref["path"])
    if p.is_absolute() or ".." in p.parts:raise ValueError("Reference path must stay inside configured private root")
    p=(root/p).resolve(strict=True)
    if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError("Reference outside configured root")
    if sha(p)!=ref["sha256"]:raise ValueError("Reference changed; revalidate "+ref["id"])
    with p.open("rb") as f:b=f.read(12)
    if not (b.startswith(b"\xff\xd8\xff") or b.startswith(b"\x89PNG\r\n\x1a\n") or b[:4]==b"RIFF" and b[8:12]==b"WEBP"):raise ValueError("Invalid image signature")
    return {"id":ref["id"],"role":ref["role"],"roles":ref.get("roles",[ref["role"]]),"path":str(p),"sha256":ref["sha256"],"source":ref.get("source"),"status":ref["status"]}
def find_album(reg,s):
    a=[r for r in reg["albums"] if s==r["id"] or norm(s)==norm(r["title"]) or norm(s) in [norm(x) for x in r.get("aliases",[])]]
    if len(a)!=1:raise ValueError("Album missing or ambiguous; supply exact album ID")
    return a[0]
def art_plan(reg,root,album,title,recording=None,characters=None,limit=3,kind="track",scene=""):
    if not isinstance(limit,int) or not 1<=limit<=20:raise ValueError("Reference limit must be 1–20")
    a=find_album(reg,album);refs={x["id"]:x for x in reg["references"]}
    if len(refs)!=len(reg["references"]):raise ValueError("Duplicate reference IDs")
    t=None
    if recording:
        exact_id(recording);t=reg.get("tracks",{}).get(recording)
        if not t:raise ValueError("Recording not indexed; refresh exact ID metadata")
        if a["id"] not in t["albums"]:raise ValueError("Recording is not indexed in this album")
        if norm(title)!=norm(t["title"]):raise ValueError("Exact recording title mismatch")
    wanted=list(dict.fromkeys(characters if characters is not None else a.get("characters",[])))
    chosen=[];missing=[]
    def pick(ids,role):
        for i in ids:
            r=refs.get(i)
            if not r or r.get("status") not in ("approved","published_style","verified_live_style"):continue
            if role=="identity" and not (set(r.get("roles",[r["role"]]))&{"identity","character"} and r.get("character_reference_allowed") is True):continue
            if role!="identity" and not set(r.get("roles",[r["role"]]))&{"style","track_style"}:continue
            if i in [x["id"] for x in chosen]:return True
            if any(x["sha256"]==r["sha256"] for x in chosen):return True
            if len(chosen)>=limit:return False
            try:chosen.append(verified_ref(reg,r,root));return True
            except (OSError,ValueError):continue
        return False
    # Identity slots reserved ahead of style; never substitute an unrelated face.
    for char in wanted:
        if not pick(a.get("character_refs",{}).get(char,reg.get("characters",{}).get(char,{}).get("refs",[])),"identity"):missing.append("identity:"+char)
    if not pick((t or {}).get("refs",[])+a.get("refs",[]),"style"):missing.append("style:"+a["id"])
    if t:pick(a.get("refs",[]),"style")
    # A track-specific reference is preferred where the album cover already served as character guidance.
    if t and len(chosen)<limit:pick((t or {}).get("refs",[]),"style")
    rules=list(dict.fromkeys(reg.get("global_rules",[])+a.get("rules",[])+(t or {}).get("rules",[])))
    forbidden=list(dict.fromkeys(a.get("forbidden",[])+(t or {}).get("forbidden",[])))
    return {"schema":1,"kind":kind,"album_id":a["id"],"album":a["title"],"title":title,"recording_id":recording,"characters":wanted,"references":chosen,"missing":missing,"status":"needs_reference_review" if missing else "attachment_plan_ready","prompt":{"scene":scene,"format":"square 1:1; exact title lettering; distinct composition","style":a.get("style","Match selected cover visually; do not infer style from title alone"),"rules":rules,"forbidden":forbidden},"attachment_receipt_required":True,"publication":"not performed"}
def suno_plan(brief,profile):
    required=("title","lyrics","style","exclude","bpm","key")
    if any(not isinstance(brief.get(k),str) or not brief[k].strip() for k in required if k!="bpm"):raise ValueError("Missing title, lyrics, style, exclude or key")
    bpm=brief.get("bpm")
    if type(bpm)!=int or not 60<=bpm<=300:raise ValueError("Choose one explicit integer BPM (60–300)")
    lyrics=brief["lyrics"].strip()
    if not re.search(r"^\[.+\]$",lyrics,re.M) or not lyrics.endswith("[End]"):raise ValueError("Use bracketed sections and final [End]")
    settings={**profile,**brief.get("settings",{})}
    if not isinstance(settings.get("voice"),str) or not settings["voice"].strip():raise ValueError("Explicit voice or instrumental profile required")
    for k in ("weirdness","style_influence","audio_influence","variety"):
        if type(settings.get(k))!=int or not 0<=settings[k]<=100:raise ValueError("Missing/invalid setting: "+k)
    for k in ("personalize","max_mode"):
        if type(settings.get(k))!=bool:raise ValueError("Missing/invalid toggle: "+k)
    if not isinstance(settings.get("duration"),str) or not re.fullmatch(r"[1-9]\d?:[0-5]\d",settings["duration"]):raise ValueError("Explicit duration mm:ss required")
    if not isinstance(settings.get("vocal_gender"),str):raise ValueError("Explicit vocal gender required")
    if settings.get("vocal_gender","").lower()=="male" and re.search(r"(?:^|,)\s*(?:male vocals|vocals)\s*(?:,|$)",brief["exclude"],re.I):raise ValueError("Exclude blocks intended voice")
    style=brief["style"].strip()+f"; constant {bpm} BPM, key {brief['key']}; no tempo changes; sing lyrics exactly as written; hard stop."
    if len(style)>1000:raise ValueError("Style exceeds 1000 characters")
    return {"schema":1,"status":"draft_only","title":brief["title"],"lyrics":lyrics,"style":style,"exclude":brief["exclude"],"settings":settings,"create_runs":1,"expected_takes":2,"draft_destination":brief.get("draft_destination"),"verify_visible_fields_before_create":True,"no_automatic_retry_after_uncertain_submission":True,"publish":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("art");a.add_argument("--registry",required=True);a.add_argument("--root",required=True);a.add_argument("--album",required=True);a.add_argument("--title",required=True);a.add_argument("--id");a.add_argument("--characters",nargs="*");a.add_argument("--limit",type=int,default=3);a.add_argument("--kind",choices=("album","track","promo"),default="track");a.add_argument("--scene",default="");a.add_argument("--out",required=True)
    a=sub.add_parser("suno");a.add_argument("--brief",required=True);a.add_argument("--profile",required=True);a.add_argument("--out",required=True)
    a=p.parse_args()
    if a.cmd=="art":d=art_plan(read(a.registry),Path(a.root),a.album,a.title,a.id,a.characters,a.limit,a.kind,a.scene)
    else:d=suno_plan(read(a.brief),read(a.profile))
    atomic(a.out,d);print(json.dumps({"output":a.out,"status":d["status"],"references":len(d.get("references",[])),"missing":d.get("missing",[])},indent=2))
if __name__=="__main__":main()
