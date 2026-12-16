"""Content-addressed stage cache; immutable copies and verified manifests."""
import hashlib, json, os, shutil, tempfile
from pathlib import Path

def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()

def key(inputs):
    return hashlib.sha256(json.dumps(inputs,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def names(root, items):
    root=Path(root)
    out=[]
    for n in items:
        p=Path(n)
        if p.is_absolute() or ".." in p.parts:raise ValueError("Unsafe relative artifact")
        f=root/p
        if f.is_symlink():raise ValueError("Symlink artifacts not supported")
        if f.is_dir():
            out.extend(str(x.relative_to(root)) for x in sorted(f.rglob("*")) if x.is_file() and not x.is_symlink())
        elif f.is_file():out.append(str(p))
        else:raise FileNotFoundError(f)
    return sorted(set(out))

def publish(cache, inputs, source, items):
    cache,source=Path(cache),Path(source)
    target=cache/key(inputs)
    cache.mkdir(parents=True,exist_ok=True)
    if target.exists():
        if not inspect(target,inputs):raise ValueError("Existing cache entry failed integrity")
        return target
    with tempfile.TemporaryDirectory(dir=cache,prefix=".pending-") as temp:
        tmp=Path(temp)/"entry";tmp.mkdir()
        manifest={}
        for n in names(source,items):
            src=source/n;dst=tmp/n;dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src,dst);manifest[n]=sha(dst)
            if sha(src)!=manifest[n]:raise ValueError("Source changed during snapshot")
        (tmp/"manifest.json").write_text(json.dumps({"inputs":inputs,"files":manifest},sort_keys=True))
        try:tmp.rename(target)
        except OSError:
            if not inspect(target,inputs):raise
    return target

def inspect(entry,inputs):
    entry=Path(entry)
    try:
        data=json.loads((entry/"manifest.json").read_text())
        if data["inputs"]!=inputs or not data["files"]:return None
        for n,h in data["files"].items():
            p=Path(n)
            if p.is_absolute() or ".." in p.parts:return None
            f=entry/p
            if not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(entry.resolve()) or sha(f)!=h:return None
        return data["files"]
    except (OSError,ValueError,KeyError,TypeError):return None

def restore(cache,inputs,dest):
    entry=Path(cache)/key(inputs);dest=Path(dest)
    files=inspect(entry,inputs)
    if not files:return False
    for n,h in files.items():
        out=dest/n
        if out.exists() and (not out.is_file() or out.is_symlink() or sha(out)!=h):
            raise ValueError("Conflicting existing artifact: "+n)
    for n,h in files.items():
        out=dest/n
        if out.exists():continue
        out.parent.mkdir(parents=True,exist_ok=True)
        if not out.parent.resolve().is_relative_to(dest.resolve()):raise ValueError("Unsafe destination")
        with tempfile.NamedTemporaryFile(dir=out.parent,delete=False) as f:tmp=Path(f.name)
        try:
            shutil.copy2(entry/n,tmp)
            if sha(tmp)!=h:raise ValueError("Cache changed during restore")
            os.replace(tmp,out)
        finally:tmp.unlink(missing_ok=True)
    return True
