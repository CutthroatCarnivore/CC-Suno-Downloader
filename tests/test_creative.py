import sys,tempfile,hashlib,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from creative_plan import art_plan,suno_plan
from creative_bundle import bundle
ID="12345678-1234-1234-1234-123456789abc"
with tempfile.TemporaryDirectory() as d:
 root=Path(d)
 refs=[]
 for name,role,roles in (("face","identity",["identity"]),("album","style",["style","character"]),("track","track_style",["track_style"])):
  f=root/(name+".jpg");f.write_bytes(b"\xff\xd8\xff"+name.encode())
  refs.append({"id":name,"role":role,"roles":roles,"path":f.name,"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"status":"approved","character_reference_allowed":name!="track"})
 reg={"albums":[{"id":"a","title":"Example Album","characters":["artist","companion"],"character_refs":{"companion":["album"]},"refs":["album"],"forbidden":["unapproved mascot"]}],"characters":{"artist":{"refs":["face"]}},"tracks":{ID:{"title":"Example (Version 1)","albums":["a"],"refs":["track"]}},"references":refs}
 p=art_plan(reg,root,"Example Album","Example (Version 1)",ID)
 assert p["status"]=="attachment_plan_ready" and [r["id"] for r in p["references"]]==["face","album","track"]
 b=bundle(p,root,root/"bundle");assert len(b["files"])==3
 assert b["provider_submission"]=="not performed"
 assert art_plan(reg,root,"a","Example (Version 1)",ID,limit=1)["missing"]
 (root/"face.jpg").write_bytes(b"changed")
 assert art_plan(reg,root,"a","Example (Version 1)",ID)["missing"]==["identity:artist"]
 try:bundle(p,root,root/"bad");raise AssertionError("Changed reference accepted")
 except ValueError:pass
 try:art_plan(reg,root,"a","Wrong title",ID);raise AssertionError("Wrong title accepted")
 except ValueError:pass
profile={"voice":"Owner-approved voice","weirdness":15,"style_influence":100,"audio_influence":100,"variety":0,"vocal_gender":"male","personalize":False,"max_mode":False,"duration":"3:30"}
brief={"title":"Fixture","lyrics":"[Verse]\nA test line\n[End]","style":"Melodic dance music","exclude":"tempo change","bpm":174,"key":"A minor"}
x=suno_plan(brief,profile);assert x["status"]=="draft_only" and x["create_runs"]==1 and not x["publish"]
try:suno_plan({**brief,"exclude":"male vocals"},profile);raise AssertionError("Contradictory voice accepted")
except ValueError:pass
try:suno_plan({**brief,"lyrics":"No tags"},profile);raise AssertionError("Missing tags accepted")
except ValueError:pass
print("Creative reference, bundle, and Suno draft tests passed.")
