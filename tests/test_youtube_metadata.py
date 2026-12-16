import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from youtube_metadata import fetch,video_fields,APIError
from metadata_prompt_bridge import convert_metadata_to_prompt,import_metadata
ids=["abcdefghijk","ABCDEFGHIJK","12345678901"]
def video(id):
    return {"id":id,"snippet":{"title":"Fixture","description":"0:00 Intro\n1:23 Hook","tags":["fixture"],"channelTitle":"Fixture channel"},"contentDetails":{"duration":"PT3M20S"}}
class Fake:
    def get(self,resource,p):
        if resource=="playlists":return {"items":[{"id":"PL12345678","snippet":{"title":"Fixture playlist"},"contentDetails":{"itemCount":4}}]}
        if resource=="playlistItems":
            seq=ids[1:] if p.get("pageToken") else [ids[0],ids[0]]
            return {"items":[{"id":str(i),"contentDetails":{"videoId":v},"snippet":{"title":"fixture","position":i}} for i,v in enumerate(seq)],**({} if p.get("pageToken") else {"nextPageToken":"next"})}
        return {"items":[video(id) for id in p["id"].split(",") if id!=ids[2]]}
r=fetch(Fake(),"https://www.youtube.com/playlist?list=PL12345678")
assert len(r["roster"])==4 and len(r["videos"])==2 and r["missing_ids"]==[ids[2]] and not r["complete"]
assert r["videos"][0]["duration"]=="PT3M20S" and r["videos"][0]["timestamp_lines"]==["0:00 Intro","1:23 Hook"]
assert fetch(Fake(),"https://youtu.be/abcdefghijk")["complete"]
assert fetch(Fake(),"https://www.youtube.com/playlist?list=PL12345678",1)["limit_reached"]
profile={"voice":"Fixture","weirdness":15,"style_influence":100,"audio_influence":100,"variety":0,"vocal_gender":"Male","personalize":False,"max_mode":False,"duration":"3:30"}
row={"url":"https://youtu.be/abcdefghijk","title":"Fixture","basis":"user_observations","provenance":"Independent fixture observation","musical_metadata":{"genre":"trance","rhythm":"steady kick"},"exclude":["fade out"]}
p=convert_metadata_to_prompt(row,profile);assert "trance" in p["style"] and not p["audio_verified"]
with tempfile.TemporaryDirectory() as t:
 assert import_metadata([row],profile,t)["entries"]==1
 assert import_metadata([row],profile,t)["changed"]==0
try:convert_metadata_to_prompt(r,profile);raise AssertionError("API display treated as independent evidence")
except ValueError:pass
print("YouTube metadata pagination, duplicate handling, duration, chapters, missing videos and independent prompt import tests passed.")
