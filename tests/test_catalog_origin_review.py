import sys,tempfile,json,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from catalog_origin_review import build
id=str(uuid.UUID(int=1))
with tempfile.TemporaryDirectory() as t:
 p=Path(t);active=p/"active";catalog=p/"catalog";d=catalog/"Tracks"/id;d.mkdir(parents=True);(d/"meta.json").write_text(json.dumps({"id":id}))
 def group(name,text,extra=False):
  f=active/"pack"/name;f.mkdir(parents=True);(f/"song.ssc").write_text(text)
  if extra:(f/"other.sm").write_text(text)
  return {"pack":"pack","song":name,"chart_keys":[name],"lowest_score":70,"records":[{"action":"timing_review"}]}
 tag="#ORIGIN:https://suno.com/song/"+id+";"
 groups=[group("valid",tag+"\n#NOTEDATA:;"),group("none","#TITLE:Fixture;"),group("double",tag+"\n"+tag),group("two",tag,True),group("wrong","https://suno.com/song/"+id),group("after","#NOTEDATA:;\n"+tag)]
 groups.append({**groups[0],"song":"../valid"})
 out=build({"groups":groups},active,catalog)
 assert out["counts"]=={"explicit_origin_catalog_match":1,"missing_origin":3,"ambiguous_origin":1,"ambiguous_or_missing_simfile":1,"path_unavailable":1},out["counts"]
 assert out["groups"][0]["recording_id"]==id and len(out["groups"][0]["simfile_sha256"])==64
 (d/"meta.json").write_text(json.dumps({"id":"wrong"}))
 assert build({"groups":groups[:1]},active,catalog)["counts"]=={"catalog_identity_mismatch":1}
print("Explicit origin resolution, conflicting/missing origins, traversal and metadata mismatch tests passed.")
