import tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from music_style_library import *
profile={"voice":"Fixture","weirdness":15,"style_influence":100,"audio_influence":100,"variety":0,"vocal_gender":"Male","personalize":False,"max_mode":False,"duration":"3:30"}
r={"url":"https://open.spotify.com/track/0123456789012345678901","title":"Fixture","evidence":[{"source":"fixture export","method":"metadata"}],"observations":{"genre":"trance","rhythm":"steady kick"},"exclude":["free time"]}
p=analyze(r,profile);assert not p["audio_verified"] and p["settings"]==profile
assert source_id("https://youtu.be/abcdefghijk")==("youtube","track","abcdefghijk")
assert source_id("https://www.youtube.com/watch?v=abcdefghijk&list=PL12345678")[1]=="playlist"
with tempfile.TemporaryDirectory() as t:
 assert update(t,[p])["changed"]==1
 assert update(t,[p])["changed"]==0
 assert update(t,[{**p,"style":"changed"}])["changed"]==1
 assert len(read(Path(t)/"style_registry.json")["entries"][p["id"]]["history"])==1
 assert "changed" in (Path(t)/"MASTER_STYLE_LIBRARY.md").read_text()
try:analyze({**r,"exclude":["male vocals"]},profile);raise AssertionError("blocked voice")
except ValueError:pass
assert clusters([r,r],profile)[0]["count"]==1
print("Music style evidence, URL identity, revision and playlist grouping tests passed.")
