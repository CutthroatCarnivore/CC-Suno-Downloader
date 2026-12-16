"""Explicitly configured private local YouTube key; never print the key."""
import argparse,getpass,os,re,stat,sys,tempfile
from pathlib import Path
def path():
    return Path.home()/".config"/"cc-production"/"youtube-api-key"
def validate(v):
    if not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_-]{20,128}",v):raise ValueError("Invalid key format")
    return v
def check_dir(d):
    s=d.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:raise ValueError("Owner-only credential directory required")
def load_key(p=None,environ=None):
    env=os.environ if environ is None else environ
    v=env.get("YOUTUBE_API_KEY") or env.get("YOUTUBE_DATA_API_KEY")
    if v:return validate(v)
    p=Path(p) if p is not None else path()
    if not p.exists() and not p.is_symlink():return None
    check_dir(p.parent)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_size>256:raise ValueError("Owner-only regular credential required")
        return validate(os.read(fd,257).decode("ascii").strip())
    finally:os.close(fd)
def store_key(v,p=None,replace=False):
    v=validate(v);p=Path(p) if p is not None else path()
    p.parent.mkdir(parents=True,mode=0o700,exist_ok=True);check_dir(p.parent)
    if p.is_symlink():raise ValueError("Symbolic link rejected")
    if p.exists():
        load_key(p,{})
        if not replace:raise ValueError("Credential already exists")
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=".youtube-")
    try:
        with os.fdopen(fd,"w",encoding="ascii") as f:
            os.fchmod(f.fileno(),0o600);f.write(v+"\n");f.flush();os.fsync(f.fileno())
        if replace:os.replace(tmp,p)
        else:os.link(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("action",choices=("configure","status"));a.add_argument("--replace",action="store_true");x=a.parse_args()
    try:
        if x.action=="configure":
            if not sys.stdin.isatty():raise ValueError("Local interactive terminal required")
            store_key(getpass.getpass("Paste YouTube API key (hidden): ").strip(),replace=x.replace);print("Credential configured; live API test required.")
        else:print("Credential configured" if load_key() else "Credential not configured")
    except (ValueError,OSError,UnicodeError) as e:a.exit(2,"Credential check/setup failed: "+type(e).__name__+"\n")
if __name__=="__main__":main()
