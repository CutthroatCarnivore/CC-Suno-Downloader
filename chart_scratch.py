"""Copy one isolated song into owner-only local scratch; verify bytes; never install."""
import hashlib,json,os,shutil,stat,tempfile,time
from pathlib import Path
FILES=("song.ssc","song.wav","lyrics.lrc","jacket.png","banner.png","bg.png")
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def manifest(folder):
    folder=Path(folder)
    out={}
    for n in FILES:
        p=folder/n
        st=p.lstat()
        if not stat.S_ISREG(st.st_mode):raise ValueError("Non-regular or linked asset: "+n)
        out[n]={"size":st.st_size,"sha256":digest(p)}
    return out
def stage(source,private_root=None):
    source=Path(source).resolve(strict=True)
    if not source.is_dir():raise ValueError("Expected source directory")
    parent=Path(private_root).resolve(strict=True) if private_root else None
    if parent:
        st=parent.stat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077:raise ValueError("Private scratch parent required")
    t=time.monotonic()
    before=manifest(source)
    if shutil.disk_usage(parent or tempfile.gettempdir()).free < sum(x["size"] for x in before.values())+64*1024*1024:raise ValueError("Insufficient scratch capacity")
    root=Path(tempfile.mkdtemp(prefix="cc-song-scratch-",dir=parent))
    root.chmod(0o700)
    folder=root/source.name
    try:
        folder.mkdir(mode=0o700)
        for n in FILES:
            shutil.copyfile(source/n,folder/n);(folder/n).chmod(0o600)
        if manifest(folder)!=before or manifest(source)!=before:raise ValueError("Source or scratch changed during copy")
        receipt={"schema":1,"scope":"isolated six-asset scratch copy; not a production install","source":str(source),"folder":str(folder),"files":before,"seconds":time.monotonic()-t}
        p=root/"receipt.json"
        with p.open("x") as f:json.dump(receipt,f,indent=2)
        p.chmod(0o600)
        return root,receipt
    except BaseException:
        shutil.rmtree(root)
        raise
def verify(root):
    root=Path(root);st=root.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077:raise ValueError("Invalid scratch root")
    p=root/"receipt.json"
    if p.is_symlink():raise ValueError("Linked receipt")
    d=json.loads(p.read_text());f=Path(d["folder"])
    if d["schema"]!=1 or f.parent!=root or f.is_symlink() or manifest(f)!=d["files"]:raise ValueError("Scratch integrity mismatch")
    return d
