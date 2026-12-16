import tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cache_qualification import compare
with tempfile.TemporaryDirectory() as t:
 p=Path(t);a=p/"cold";b=p/"warm"
 for d in (a,b):
  (d/"ga").mkdir(parents=True)
  (d/"charts.json").write_text("synthetic")
  (d/"ga"/"proof.json").write_text("synthetic proof")
 c={"stage":"native_candidates","cache_hit":False,"seconds":10,"key":"fixture"}
 w={**c,"cache_hit":True,"seconds":.5}
 assert compare(a,b,["charts.json","ga"],c,w)["stage_speedup"]==20
 for bad in ({**w,"key":"wrong"},{**w,"cache_hit":False},{**w,"seconds":0}):
  try:compare(a,b,["charts.json","ga"],c,bad);raise AssertionError("invalid receipt accepted")
  except ValueError:pass
 (b/"ga"/"extra.json").write_text("unexpected")
 try:compare(a,b,["charts.json","ga"],c,w);raise AssertionError("extra artifact accepted")
 except ValueError:pass
 (b/"ga"/"extra.json").unlink()
 (b/"ga"/"link").symlink_to(a/"charts.json")
 try:compare(a,b,["charts.json","ga"],c,w);raise AssertionError("symlink accepted")
 except ValueError:pass
print("Cache qualification comparison tests passed.")
