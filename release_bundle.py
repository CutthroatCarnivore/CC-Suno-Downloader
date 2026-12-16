#!/usr/bin/env python3
"""Prepare a verified, non-submitting release bundle from an explicit manifest."""
import argparse,json,tempfile,shutil,zipfile,hashlib
from pathlib import Path
from creative_plan import read,sha
from production_tools import release_review
def package(manifest,root,out):
    root=Path(root).resolve(strict=True);out=Path(out)
    if out.exists():raise FileExistsError(out)
    review=release_review(manifest,root)
    if review["status"]!="metadata_and_files_ready":raise ValueError("Release checks blocked: "+str(review["issues"]))
    out.parent.mkdir(parents=True,exist_ok=True)
    files=[];clean={k:v for k,v in manifest.items() if k!="tracks"};clean["tracks"]=[]
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".release-") as temp:
        target=Path(temp)/"package.zip"
        with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for i,row in enumerate(manifest["tracks"],1):
                r=dict(row)
                for k in ("audio","artwork"):
                    src=(root/row[k]).resolve(strict=True)
                    suffix=src.suffix.lower()
                    if suffix not in ((".wav",".flac",".aiff",".aif",".mp3") if k=="audio" else (".jpg",".jpeg",".png")):raise ValueError("Unsupported file type")
                    name=f"tracks/{i:03d}/{k}"+suffix
                    if sha(src)!=row[k+"_sha256"]:raise ValueError("Source changed")
                    z.write(src,name);r[k]=name;files.append((name,row[k+"_sha256"]))
                clean["tracks"].append(r)
            z.writestr("release.json",json.dumps(clean,indent=2,ensure_ascii=False))
            z.writestr("REVIEW.txt","Preparation only; verify decoded audio, artwork, rights, metadata and distributor rules before submission. No release submitted.")
        with zipfile.ZipFile(target) as z:
            for name,h in files:
                digest=hashlib.sha256()
                with z.open(name) as f:
                    for chunk in iter(lambda:f.read(1024*1024),b""):digest.update(chunk)
                if digest.hexdigest()!=h:raise ValueError("Archive integrity mismatch")
        if out.exists():raise FileExistsError(out)
        # Exclusive destination prevents replacing an existing archive.
        with out.open("xb") as dst,target.open("rb") as src:shutil.copyfileobj(src,dst)
    return {"status":"prepared_not_submitted","files_verified":len(files),"archive_sha256":sha(out)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest");p.add_argument("--root",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    print(json.dumps(package(read(a.manifest),a.root,a.out),indent=2))
if __name__=="__main__":main()
