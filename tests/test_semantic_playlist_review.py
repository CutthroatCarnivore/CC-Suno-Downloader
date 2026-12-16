import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from semantic_playlist_review import summarize,markdown
profile={"voice":"Fixture","weirdness":15,"style_influence":100,"audio_influence":100,"variety":0,"vocal_gender":"Male","personalize":False,"max_mode":False,"duration":"3:30"}
p={"id":"fixture","style":"trance; bright synth","exclude":"fade out","observations":{"genre":"trance","production":"bright synth"},"audio_measurements":{"source_sha256":"hash"},"settings":profile}
def row(id):
 return {"id":id,"status":"measured","source_sha256":"hash","windows":[{}, {}, {}],"suggestions":{k:[{"label":v,"mean_relative_score":.4}] for k,v in (("genre","trance"),("mood","uplifting music"),("instrumentation","piano"),("vocals","instrumental"))}}
report={"schema":1,"model_receipt_sha256":"model","rows":[row("a"),row("b")]}
r=summarize(report,{"title":"Fixture","tracks":[{"id":"a"},{"id":"b"},{"id":"c"}]},{"a":p,"b":p},profile,"https://suno.com/playlist/00000000-0000-4000-8000-000000000000")
assert r["matched"]==2 and r["unmatched"]==["c"]
d=r["groups"][0]["draft"];assert d["settings"]==profile and d["status"]=="playlist_review_required"
assert "instrumental" not in d["style"] and "piano" in d["style"] and "Coverage: 2/3" in markdown(r)
print("Semantic playlist evidence and draft settings preservation tests passed.")
