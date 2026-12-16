import sys,tempfile,stat
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from chart_scratch import FILES,stage,verify
with tempfile.TemporaryDirectory() as t:
 p=Path(t);src=p/"source";src.mkdir()
 for n in FILES:(src/n).write_bytes(n.encode())
 root,d=stage(src,p);assert verify(root)==d
 assert stat.S_IMODE(root.stat().st_mode)==0o700
 assert all(stat.S_IMODE((Path(d["folder"])/n).stat().st_mode)==0o600 for n in FILES)
 assert Path(d["folder"]).name==src.name
 (Path(d["folder"])/"song.ssc").write_text("changed")
 try:verify(root);raise AssertionError("tamper accepted")
 except ValueError:pass
 (src/"song.ssc").unlink();(src/"song.ssc").symlink_to(src/"song.wav")
 try:stage(src,p);raise AssertionError("symlink accepted")
 except ValueError:pass
print("Scratch copy, owner-only permissions, tampering and symlink tests passed.")
