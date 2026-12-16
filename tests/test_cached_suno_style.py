import sys,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cached_suno_style import ingest
from visual_style_plan import catalog_lookup,plan,cached_context
from creative_plan import sha
id="00000000-0000-4000-8000-000000000001";album="00000000-0000-4000-8000-000000000002"
profile={"voice":"Fixture","weirdness":15,"style_influence":100,"audio_influence":100,"variety":0,"vocal_gender":"Male","personalize":False,"max_mode":False,"duration":"3:30"}
with tempfile.TemporaryDirectory() as t:
 p=Path(t);d=p/"Tracks"/id;d.mkdir(parents=True)
 (d/"meta.json").write_text(json.dumps({"id":id,"title":"Fixture","display_tags":"trance","metadata":{"tags":"steady kick; bright synth","negative_tags":"free time"}}))
 a=p/"Albums"/album;a.mkdir(parents=True)
 (a/"album.json").write_text(json.dumps({"id":album,"name":"Album","tracks":[{"id":id},{"id":id}]}))
 r=ingest(p,"https://suno.com/album/"+album,profile,p/"library")
 assert r["roster_count"]==1 and r["analyzed_count"]==1 and r["clusters"][0]["count"]==1
 assert (p/"library"/"collections"/(album+".md")).is_file()
 f=p/"fixture.jpg";f.write_bytes(b"\xff\xd8\xfffixture");h=sha(f)
 ref={"id":"r","role":"style","path":f.name,"sha256":h,"status":"approved"}
 reg={"albums":[{"id":album,"title":"Album","refs":["r"]}],"tracks":{id:{"title":"Fixture","albums":[album],"refs":["r"]}},"references":[ref]}
 styles={"by_hash":{h:"foil"},"styles":{"foil":{"description":"prismatic test"}}}
 out=plan(reg,styles,p,"https://suno.com/song/"+id)
 assert out["style_id"]=="foil" and out["provider_execution"]=="not performed"
 assert cached_context(p,catalog_lookup(reg,"https://suno.com/song/"+id))["recordings"][0]["original_style"]=="steady kick; bright synth"
print("Cached Suno ingestion and hash-grounded artwork handoff tests passed.")
