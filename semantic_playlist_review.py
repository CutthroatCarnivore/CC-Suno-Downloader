"""Create review-required playlist presets from authorized local model evidence and existing style records."""
import collections,json,math,os,tempfile
from pathlib import Path
from creative_plan import atomic,read,norm
from music_style_library import analyze
def validated_rows(report):
    if report.get("schema")!=1 or not report.get("model_receipt_sha256"):raise ValueError("Unbound semantic report")
    rows={}
    for r in report["rows"]:
        if r["id"] in rows:raise ValueError("Duplicate semantic ID")
        if r["status"]=="measured":
            if not r.get("source_sha256") or len(r.get("windows",[]))!=3:raise ValueError("Incomplete audio evidence")
            for key in ("genre","mood","instrumentation","vocals"):
                options=r["suggestions"][key]
                if not options or any(not isinstance(v["label"],str) or not math.isfinite(v["mean_relative_score"]) or not 0<=v["mean_relative_score"]<=1 for v in options):raise ValueError("Bad ranking")
        rows[r["id"]]=r
    return rows

def summarize(report,roster,presets,profile,source):
    measured=validated_rows(report);groups={};unmatched=[]
    ids=list(dict.fromkeys(t["id"] for t in roster["tracks"]))
    for id in ids:
        p=presets.get(id);r=measured.get(id)
        if not p or not r or r["status"]!="measured" or p.get("audio_measurements",{}).get("source_sha256")!=r.get("source_sha256"):
            unmatched.append(id);continue
        # Primary supplied genre is retained independently of model rankings.
        genre=norm(p["observations"].get("genre","unclassified").split(",")[0]) or "unclassified"
        groups.setdefault(genre,[]).append((id,p,r))
    reports=[]
    for name,members in sorted(groups.items(),key=lambda t:(-len(t[1]),t[0])):
        n=len(members);counts={}
        for field in ("genre","mood","instrumentation","vocals"):
            counter=collections.Counter(r["suggestions"][field][0]["label"] for _,_,r in members)
            counts[field]=[{"label":label,"count":count,"total":n} for label,count in counter.most_common()]
        # Use the most recurrent exact source style rather than invent an unsupported genre average.
        p=sorted((p for _,p,_ in members),key=lambda p:(-sum(q["style"]==p["style"] for _,q,_ in members),p["id"]))[0]
        obs={"genre":p["observations"].get("genre",name),"production":p["observations"].get("production",p["style"])}
        # Add only consistent high-support mood/instrument candidates as tentative draft suggestions.
        suggestions=[]
        for field in ("mood","instrumentation"):
            top=counts[field][0]
            if top["count"]>=max(2,math.ceil(.6*n)):suggestions.append(top["label"])
        if suggestions:
            proposed="; ".join(suggestions)
            if len("; ".join(obs.values())+"; "+proposed)<=950:obs["mood"]=proposed
        record={"url":source,"title":roster["title"]+" — "+name,"evidence":[{"source":"owner-local requested production styles; exact recording roster","method":"cached_analysis"},{"source":"local CLAP three-window relative rankings; hypotheses only","method":"audio_measurement"}],"observations":obs,"exclude":[x.strip() for x in p["exclude"].split(",") if x.strip()]}
        try:draft=analyze(record,profile)
        except ValueError:
            # Do not silently lose source material; retain existing representative for review.
            draft={**p,"settings":{k:profile[k] for k in p["settings"]},"status":"representative_review_required"}
        draft["status"]="playlist_review_required";draft["scope"]="proposed style; model labels not confirmed; do not automatically submit"
        reports.append({"genre":name,"count":n,"recording_ids":[id for id,_,_ in members],"model_top_label_counts":counts,"representative_id":p["id"],"draft":draft})
    return {"schema":1,"title":roster["title"],"source":source,"roster_count":len(ids),"matched":len(ids)-len(unmatched),"unmatched":unmatched,"model_receipt_sha256":report["model_receipt_sha256"],"groups":reports,"status":"review_required","scope":"authorized local recordings and existing owner observations; model suggestions are not calibrated probabilities"}
def markdown(result):
    lines=["# "+result["title"]+" — playlist style proposals","","Review required. Model rankings are comparative suggestions, not measured instrument presence or verified genre. Existing voice settings preserved.","",f"Coverage: {result['matched']}/{result['roster_count']} recordings.",""]
    for g in result["groups"]:
        p=g["draft"];lines += ["## "+g["genre"],"",f"{g['count']} recordings | representative: {g['representative_id']}","","**Proposed Suno style**","",p["style"],"","**Exclude styles**","",p["exclude"] or "(Review before use)","","**Advanced settings**",""]+[f"- {k}: {v}" for k,v in p["settings"].items()]
        lines+=["","**Top-ranked local model labels (recording counts)**",""]
        for field,rows in g["model_top_label_counts"].items():
            lines.append("- "+field+": "+", ".join(f"{r['label']} ({r['count']}/{r['total']})" for r in rows))
        lines+=[""]
    return "\n".join(lines)+"\n"
def save(result,out):
    out=Path(out);atomic(out,result)
    with tempfile.NamedTemporaryFile(dir=out.parent,mode="w",encoding="utf-8",delete=False) as f:f.write(markdown(result));temp=f.name
    os.chmod(temp,0o600);os.replace(temp,out.with_suffix(".md"))
