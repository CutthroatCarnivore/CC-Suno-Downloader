#!/usr/bin/env python3
"""Create and verify explicit scoped file manifests for an authorized worker.
Local-only; does not provision machines, transmit data, or execute a remote job.
"""
import argparse,hashlib,json,os,shutil,tempfile
from pathlib import Path,PurePosixPath
def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def safe(root,name):
    if not isinstance(name,str) or "\\" in name:raise ValueError("Invalid path")
    p=PurePosixPath(name)
    if p.is_absolute() or not p.parts or ".." in p.parts or p.as_posix()!=name:raise ValueError("Unsafe relative path")
    root=Path(root).resolve(strict=True);target=root/p
    if any((root.joinpath(*p.parts[:i])).is_symlink() for i in range(1,len(p.parts)+1)):raise ValueError("Symlinks disallowed")
    if not target.resolve().is_relative_to(root) or not target.is_file():raise ValueError("Missing or out-of-scope file")
    return target
def manifest(root,files,scope):
    if not isinstance(scope,dict) or not scope.get("recording_id") or not scope.get("purpose"):raise ValueError("Explicit scope required")
    if not files or len(files)!=len(set(files)):raise ValueError("Empty or duplicate file list")
    rows=[]
    for name in sorted(files):
        p=safe(root,name);rows.append({"path":name,"size":p.stat().st_size,"sha256":sha(p)})
    return {"schema":1,"scope":scope,"files":rows,"total_bytes":sum(r["size"] for r in rows)}
def verify(root,m,exact=False):
    if m.get("schema")!=1:raise ValueError("Unknown manifest version")
    expected=manifest(root,[r["path"] for r in m["files"]],m["scope"])
    if expected!=m:raise ValueError("Manifest mismatch")
    if exact:
        root=Path(root).resolve()
        entries=list(root.rglob("*"))
        if any(p.is_symlink() for p in entries):raise ValueError("Unexpected symlink")
        actual={p.relative_to(root).as_posix() for p in entries if p.is_file()}
        if actual!={r["path"] for r in m["files"]}:raise ValueError("Unlisted files")
    return True
def prepare(root,m,dest):
    root=Path(root).resolve(strict=True);dest=Path(dest)
    if dest.exists():raise FileExistsError(dest)
    verify(root,m)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".worker-") as tmp:
        stage=Path(tmp)/"payload";stage.mkdir(mode=0o700)
        for r in m["files"]:
            p=safe(root,r["path"]);out=stage/r["path"];out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out);os.chmod(out,0o600)
        verify(stage,m,exact=True)
        stage.rename(dest)
    return {"status":"local_scope_verified","files":len(m["files"]),"total_bytes":m["total_bytes"],"transfer":"not performed","execution":"not performed"}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("manifest");a.add_argument("--root",required=True);a.add_argument("--scope",required=True);a.add_argument("--files",required=True);a.add_argument("--out",required=True)
    a=s.add_parser("verify");a.add_argument("--root",required=True);a.add_argument("--manifest",required=True);a.add_argument("--exact",action="store_true")
    a=s.add_parser("prepare");a.add_argument("--root",required=True);a.add_argument("--manifest",required=True);a.add_argument("--out",required=True)
    a=p.parse_args()
    if a.cmd=="manifest":
        d=manifest(a.root,json.loads(Path(a.files).read_text()),json.loads(Path(a.scope).read_text()))
        with Path(a.out).open("x") as f:json.dump(d,f,indent=2)
        print("Manifest written locally")
    elif a.cmd=="verify":verify(a.root,json.loads(Path(a.manifest).read_text()),a.exact);print("verified")
    else:print(json.dumps(prepare(a.root,json.loads(Path(a.manifest).read_text()),a.out),indent=2))
if __name__=="__main__":main()
