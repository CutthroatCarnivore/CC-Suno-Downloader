import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from production_tools import *
assert route("suno",[{"id":"a","available":True,"capabilities":["authenticated_suno"]}])["selected"] is None
assert route("chart",[{"id":"a","available":True,"capabilities":["native_chart_engine","shared_storage"],"playing_or_streaming":True}],True)["status"]=="blocked"
assert lyric_review("[Chorus]\nThrough the fire\nThrough the fire",["through the fire"])["cliche_matches"][0]["count"]==2
assert take_review([{"id":"1","composition_id":"a","ratings":{}}])[0]["recommendation"] is None
assert art_review({"characters":["a"]},{"likeness":"not_applicable"})["status"]=="review_required"
assert len(highlight_plan([{"seconds":10,"priority":9,"evidence":"marker"},{"seconds":11,"priority":8,"evidence":"marker"}],30))==1
assert clip_command("a.mp4","b.mp4",0,5)[2]=="-n"
assert release_review({"tracks":[]},Path.cwd())["status"]=="blocked"
assert rank_audit([{"id":"a","charts":{"Hard":{"score":70},"Easy":{"score":90}}}])[0]["difficulty"]=="Hard"
assert feedback_plan([{"source":"explicit playtest feedback","id":"a","difficulty":"Hard","measure":3,"kind":"sync","note":"early"}])[0]["action"]=="review timing first"
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/"a").write_text("ok")
 assert verify_files(p,[{"path":"a","sha256":sha(p/"a")}])[0]["status"]=="verified"
 assert verify_files(p,[{"path":"../a","sha256":"x"}])[0]["status"]=="outside_root"
print("Production tools tests passed.")
