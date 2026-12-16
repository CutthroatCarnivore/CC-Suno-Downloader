"""Immutable, content-verified checkpoints for expensive deterministic planning stages."""
import hashlib,json,os,tempfile
from pathlib import Path
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def path(root,identity):return Path(root)/(digest(identity)+".json")
def load(root,identity):
    p=path(root,identity)
    if not p.exists():return None
    d=json.loads(p.read_text())
    if d["identity"]!=identity or d["sha256"]!=digest(d["result"]):raise ValueError("Checkpoint integrity failure")
    return d["result"]
def save(root,identity,result):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    p=path(root,identity);existing=load(root,identity)
    if existing is not None:
        if existing!=result:raise ValueError("Conflicting checkpoint")
        return p
    with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:
        tmp=Path(f.name);f.write(canonical({"identity":identity,"result":result,"sha256":digest(result)}));f.flush();os.fsync(f.fileno())
    try:
        try:os.link(tmp,p)
        except FileExistsError:
            if load(root,identity)!=result:raise ValueError("Conflicting checkpoint")
    finally:tmp.unlink(missing_ok=True)
    return p
