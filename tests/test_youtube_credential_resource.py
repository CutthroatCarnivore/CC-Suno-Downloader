import sys,tempfile,stat
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from youtube_credential import load_key,store_key
from resource_guardian import classify
k="fixture_01234567890123456789"
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/"private"/"key";assert load_key(p,{}) is None
 store_key(k,p);assert load_key(p,{})==k and stat.S_IMODE(p.stat().st_mode)==0o600
 try:store_key(k,p);raise AssertionError("overwrite accepted")
 except ValueError:pass
 p.chmod(0o644)
 try:load_key(p,{});raise AssertionError("insecure permissions accepted")
 except ValueError:pass
 p.chmod(0o600);link=p.parent/"link";link.symlink_to(p)
 try:load_key(link,{});raise AssertionError("symlink accepted")
 except OSError:pass
lines=["/Applications/OBS.app/Contents/MacOS/OBS","/opt/game/ITGmania","/tmp/observer"]
assert not classify(lines)["heavy_work_review_permitted"]
assert classify(lines,True)["status"]=="owner_confirmed_idle"
assert classify(lines,True)["heavy_work_review_permitted"]
print("Local credential and session-specific resource review tests passed.")
