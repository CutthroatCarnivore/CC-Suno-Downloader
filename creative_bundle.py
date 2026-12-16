"""Create verified local attachment bundles without invoking an image or Suno provider."""
import argparse,json,os,shutil,tempfile
from pathlib import Path
from creative_plan import sha,read,atomic
def bundle(plan,root,dest):
    root=Path(root).resolve(strict=True);dest=Path(dest)
    if plan["status"]!="attachment_plan_ready":raise ValueError("Resolve missing references first")
    if not plan.get("references"):raise ValueError("No references")
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".creative-") as tmp:
        stage=Path(tmp)/"bundle";stage.mkdir(mode=0o700)
        files=[]
        for i,r in enumerate(plan["references"],1):
            src=Path(r["path"]).resolve(strict=True)
            if not src.is_relative_to(root) or sha(src)!=r["sha256"]:raise ValueError("Reference escaped root or changed")
            name=f"reference-{i:02d}"+src.suffix.lower()
            out=stage/name;shutil.copyfile(src,out);os.chmod(out,0o600)
            if sha(out)!=r["sha256"]:raise ValueError("Copy integrity failed")
            files.append({"file":name,"reference_id":r["id"],"roles":r.get("roles",[r["role"]]),"sha256":r["sha256"]})
        manifest={"schema":1,"title":plan["title"],"album_id":plan["album_id"],"recording_id":plan["recording_id"],"files":files,"prompt":plan["prompt"],"status":"local_bundle_ready","provider_submission":"not performed","attachment_receipt_required":True}
        atomic(stage/"manifest.json",manifest);stage.rename(dest)
    return manifest
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("--root",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    print(json.dumps(bundle(read(a.plan),a.root,a.out),ensure_ascii=False,indent=2))
