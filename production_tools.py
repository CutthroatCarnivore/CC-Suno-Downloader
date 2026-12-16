#!/usr/bin/env python3
"""Portable production coordination and evidence checks. No provider writes or automatic publishing."""
import argparse,csv,hashlib,json,math,re,subprocess,sys,unicodedata
from collections import Counter
from pathlib import Path
from creative_plan import atomic,read,sha

TASKS={
 "art":("image_references","image_generation"),"lyrics":("text_generation",),
 "suno":("authenticated_suno","explicit_submit_authority"),"assets":("authorized_toolkit","shared_storage"),
 "chart":("native_chart_engine","shared_storage"),"chart-review":("independent_scorecard",),
 "cloud-analysis":("compatible_runtime","private_input_authorized"),"build":("source_checkout","compatible_runtime"),
 "clip":("ffmpeg","recording_access"),"karaoke":("ffmpeg","official_lrc"),"social":("text_generation",),
 "distribution":("release_assets","rights_metadata"),"publish":("verified_release","authorized_channel"),
 "audit":("read_only_catalog",),"backup":("shared_storage",)}
def route(task,workers,heavy=False):
    req=set(TASKS[task]);candidates=[]
    for w in workers:
        if not w.get("available") or not req<=set(w.get("capabilities",[])):continue
        if heavy and w.get("playing_or_streaming"):continue
        candidates.append(w)
    candidates.sort(key=lambda w:(w.get("load",1),w.get("cost_rank",1),w["id"]))
    return {"task":task,"required":sorted(req),"eligible":[w["id"] for w in candidates],"selected":candidates[0]["id"] if candidates else None,"status":"routable" if candidates else "blocked","assignment":"recommendation_only"}

def words(s):return re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?",unicodedata.normalize("NFKC",s).casefold(),re.U)
def lyric_review(s,cliches=()):
    lines=[x.strip() for x in s.splitlines() if x.strip() and not re.fullmatch(r"\[.*\]",x.strip())]
    tokens=words(" ".join(lines));flat=" ".join(tokens);counts=Counter(" ".join(words(x)) for x in lines)
    hits=[]
    for x in cliches:
        term=" ".join(words(x))
        if term:
            n=len(re.findall(r"(?<!\w)"+re.escape(term)+r"(?!\w)",flat))
            if n:hits.append({"phrase":x,"count":n})
    return {"lines":len(lines),"words":len(tokens),"unique_word_ratio":round(len(set(tokens))/max(1,len(tokens)),3),"cliche_matches":hits,"repeated_lines":[{"line":x,"count":n} for x,n in counts.items() if n>1],"word_counts_per_line":[len(words(x)) for x in lines],"review":"advisory; repeated hooks can be intentional; originality, stress, rhyme and meaning require human review"}

def take_review(rows):
    # No synthetic metrics or global winner for different compositions.
    groups={}
    for r in rows:
        g=r.get("composition_id")
        if not g:raise ValueError("Explicit verified composition identity required")
        if not r.get("id") or any(x.get("id")==r["id"] for x in groups.get(g,[])):raise ValueError("Missing or duplicate take ID")
        groups.setdefault(g,[]).append(r)
    out=[]
    weights={"voice":.25,"hook":.25,"stamina":.25,"mix":.15,"lyrics":.10}
    for g,rs in groups.items():
        scored=[];missing=[]
        for r in rs:
            m=r.get("ratings",{})
            if not all(type(m.get(k)) in (int,float) and math.isfinite(m[k]) and 0<=m[k]<=100 for k in weights) or not r.get("evidence"):
                missing.append(r["id"]);continue
            scored.append({"id":r["id"],"score":round(sum(m[k]*v for k,v in weights.items()),2)})
        scored.sort(key=lambda r:(-r["score"],r["id"]))
        out.append({"composition_id":g,"ranked":scored,"unrated":missing,"recommendation":scored[0]["id"] if scored and not missing else None,"status":"review_required","no_automatic_unpublish":True})
    return out

def art_review(plan,checks):
    required=("likeness","character_continuity","anatomy","title_spelling","artist_spelling","style","forbidden_elements","thumbnail","crop")
    missing=[k for k in required if checks.get(k) not in ("pass","fail","not_applicable")]
    failures=[k for k in required if checks.get(k)=="fail"]
    if plan.get("characters") and checks.get("likeness")=="not_applicable":failures.append("likeness_required")
    if plan.get("missing"):failures+=plan["missing"]
    return {"status":"review_passed" if not missing and not failures and checks.get("reviewer") else "review_required","missing":missing,"failures":failures,"reviewer":checks.get("reviewer"),"not_a_visual_model":True}

def highlight_plan(events,duration,limit=5,pre=5,post=7):
    if not math.isfinite(duration) or duration<=0 or limit<0 or pre<0 or post<=0:raise ValueError("Invalid duration/limits")
    chosen=[]
    for e in sorted(events,key=lambda e:(-e["priority"],e["seconds"])):
        t=e["seconds"]
        if not 0<=t<duration or not e.get("evidence"):continue
        a=max(0,t-pre);b=min(duration,t+post)
        if any(a<x["end"] and b>x["start"] for x in chosen):continue
        chosen.append({"start":a,"end":b,"reason":e.get("reason","event"),"evidence":e["evidence"]})
        if len(chosen)>=limit:break
    return sorted(chosen,key=lambda x:x["start"]) if limit else []

def clip_command(source,out,start,end):
    if not 0<=start<end:raise ValueError("Invalid clip range")
    if Path(source).resolve()==Path(out).resolve():raise ValueError("Never overwrite input")
    # Keep whole frame, no fabricated score/HUD or destructive crop.
    return ["ffmpeg","-nostdin","-n","-ss",str(start),"-i",str(source),"-t",str(end-start),"-vf","scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2","-c:v","libx264","-preset","fast","-c:a","aac",str(out)]

def release_review(manifest,root):
    root=Path(root).resolve();issues=[];seen=set()
    for k in ("artist","title","rights_confirmed","release_date"):
        if not manifest.get(k):issues.append("missing:"+k)
    if manifest.get("rights_confirmed") is not True:issues.append("rights_unverified")
    if not manifest.get("tracks"):issues.append("empty_release")
    for row in manifest.get("tracks",[]):
        id=row.get("id")
        if not id or id in seen:issues.append("missing_or_duplicate_recording")
        seen.add(id)
        for k in ("title","version","writers","explicit","audio","artwork"):
            if k not in row or row[k] is None or row[k]=="" or row[k]==[]:issues.append(str(id)+":missing:"+k)
        for k in ("audio","artwork"):
            if not row.get(k):continue
            p=(root/row[k]).resolve()
            if not p.is_relative_to(root) or not p.is_file():issues.append(str(id)+":invalid:"+k)
            elif not row.get(k+"_sha256") or sha(p)!=row[k+"_sha256"]:issues.append(str(id)+":unverified:"+k)
    return {"status":"metadata_and_files_ready" if not issues else "blocked","issues":issues,"remaining":["decode and measure masters","verify current distributor artwork and audio requirements","review rights and credits","owner approval"],"submission":"not performed"}

def rank_audit(records):
    rows=[]
    for r in records:
        for d,c in r.get("charts",{}).items():
            s=c.get("score")
            if type(s) not in (int,float) or not math.isfinite(s):continue
            rows.append({"id":r["id"],"difficulty":d,"score":s,"flags":c.get("flags",[]),"priority":round(100-s+5*len(c.get("flags",[])),3)})
    return sorted(rows,key=lambda x:(-x["priority"],x["id"],x["difficulty"]))

def feedback_plan(receipts):
    groups={}
    for r in receipts:
        if r.get("source")!="explicit playtest feedback":continue
        key=(r.get("id"),r.get("difficulty"),r.get("measure"),r.get("kind"))
        if None in key or type(key[2])!=int or key[2]<0:continue
        groups.setdefault(key,[]).append(r.get("note",""))
    return [{"id":k[0],"difficulty":k[1],"measure":k[2],"issue":k[3],"observations":v,"action":"review timing first" if k[3]=="sync" else "preserve positive pattern" if k[3]=="positive" else "inspect and test isolated candidate"} for k,v in sorted(groups.items())]

def verify_files(root,items):
    root=Path(root).resolve();results=[]
    for r in items:
        p=(root/r["path"]).resolve()
        status="missing"
        if not p.is_relative_to(root):status="outside_root"
        elif p.is_file():status="verified" if sha(p)==r["sha256"] else "changed"
        results.append({"path":r["path"],"status":status})
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("task",choices=("route","lyrics","takes","art-review","highlights","release","audit","feedback","verify"));p.add_argument("input");p.add_argument("--out",required=True);a=p.parse_args();d=read(a.input)
    funcs={"route":lambda:route(d["task"],d["workers"],d.get("heavy",False)),"lyrics":lambda:lyric_review(d["lyrics"],d.get("cliches",[])),"takes":lambda:take_review(d["takes"]),"art-review":lambda:art_review(d["plan"],d["checks"]),"highlights":lambda:highlight_plan(d["events"],d["duration"],d.get("limit",5)),"release":lambda:release_review(d["manifest"],d["root"]),"audit":lambda:rank_audit(d["records"]),"feedback":lambda:feedback_plan(d["receipts"]),"verify":lambda:verify_files(d["root"],d["files"])}
    result=funcs[a.task]();atomic(a.out,result);print(json.dumps({"output":a.out,"status":"report_written"}))
if __name__=="__main__":main()
