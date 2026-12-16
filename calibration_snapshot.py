"""Freeze a SQLite calibration database for fair independent candidate comparisons."""
import sqlite3,hashlib
from pathlib import Path
def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def snapshot(source,destination):
    source=Path(source).resolve(strict=True);destination=Path(destination)
    if destination.exists():raise FileExistsError(destination)
    if source==destination.resolve():raise ValueError("Cannot overwrite source")
    src=sqlite3.connect(source.as_uri()+"?mode=ro",uri=True,timeout=30)
    try:
        dst=sqlite3.connect(destination,timeout=30)
        try:src.backup(dst)
        finally:dst.close()
    finally:src.close()
    destination.chmod(0o600)
    return sha(destination)
def verify_snapshot(path,digest):
    if sha(path)!=digest:raise ValueError("Calibration snapshot changed")
    return True
def verify_artifact(path,expected):
    if not expected or sha(path)!=expected:raise ValueError("Candidate artifact changed or missing fingerprint")
    return True
