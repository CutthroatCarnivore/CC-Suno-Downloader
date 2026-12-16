"""Provider-neutral preflight: compare actual observed fields and attachment receipts."""
from pathlib import Path
from creative_plan import sha
from job_ledger import fingerprint

def check_suno(draft,observed):
    errors=[]
    for k in ("title","lyrics","style","exclude"):
        if observed.get(k)!=draft.get(k):errors.append(k)
    for k,v in draft["settings"].items():
        if type(observed.get("settings",{}).get(k)) is not type(v) or observed["settings"][k]!=v:errors.append("settings."+k)
    if draft.get("create_runs")!=1 or draft.get("publish") is not False:errors.append("scope")
    return {"status":"verified" if not errors else "blocked","mismatches":errors,"request_digest":fingerprint(draft),"actual_submission":"not performed"}
def check_art(bundle,root,observed):
    root=Path(root).resolve(strict=True);expected=[]
    for r in bundle["files"]:
        p=(root/r["file"]).resolve(strict=True)
        if not p.is_relative_to(root) or sha(p)!=r["sha256"]:raise ValueError("Reference integrity failed")
        expected.append(r["sha256"])
    actual=observed.get("attached_sha256",[])
    # Tool-specific adapter must produce this from the uploaded bytes/node receipt.
    ok=bool(expected) and expected==actual and bool(observed.get("provider")) and bool(observed.get("evidence"))
    return {"status":"verified" if ok else "blocked","expected_count":len(expected),"observed_count":len(actual),"request_digest":fingerprint(bundle),"actual_submission":"not performed"}
