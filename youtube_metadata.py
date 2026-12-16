#!/usr/bin/env python3
"""Official YouTube Data API v3 reference metadata, transient display only."""
import argparse,json,os,re,time
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
from reference_identity import identify
from youtube_credential import load_key

VIDEO_ID=re.compile(r"[A-Za-z0-9_-]{11}")
PLAYLIST_ID=re.compile(r"[A-Za-z0-9_-]{8,100}")
class APIError(RuntimeError):pass

class Client:
    def __init__(self,key,min_interval=6.1):
        if not key:raise APIError("Set YOUTUBE_API_KEY in your environment")
        self.key=key;self.last=None;self.interval=min_interval
    def get(self,resource,params):
        if resource not in ("videos","playlists","playlistItems"):raise ValueError("Unsupported resource")
        if self.last is not None:time.sleep(max(0,self.interval-(time.monotonic()-self.last)))
        self.last=time.monotonic()
        req=Request("https://www.googleapis.com/youtube/v3/"+resource+"?"+urlencode(params),headers={"X-Goog-Api-Key":self.key,"Accept":"application/json"})
        try:
            with urlopen(req,timeout=15) as response:
                return json.loads(response.read(8*1024*1024))
        except HTTPError as e:raise APIError("YouTube API HTTP "+str(e.code)+"; check key, quota or access") from None
        except (URLError,TimeoutError,ValueError) as e:raise APIError("YouTube API request failed: "+type(e).__name__) from None

def video_fields(item):
    s=item.get("snippet",{});c=item.get("contentDetails",{})
    desc=s.get("description","")
    # Preserve timestamp-bearing source lines verbatim; not inferred musical sections.
    chapters=[line for line in desc.splitlines() if re.match(r"^\s*(?:\d{1,3}:)?\d{1,2}:[0-5]\d\s+\S",line)]
    return {"id":item["id"],"title":s.get("title"),"channel":s.get("channelTitle"),"description":desc,"tags":s.get("tags",[]),"timestamp_lines":chapters,"duration":c.get("duration"),"category_id":s.get("categoryId"),"published_at":s.get("publishedAt")}

def fetch(client,url,max_items=500):
    r=identify(url)
    if r["platform"]!="youtube" or not 1<=max_items<=5000:raise ValueError("Expected YouTube reference and valid limit")
    if r["kind"]=="track":
        if not VIDEO_ID.fullmatch(r["id"]):raise ValueError("Invalid video ID")
        v=client.get("videos",{"part":"snippet,contentDetails","id":r["id"]}).get("items",[])
        return {"source":"YouTube Data API v3","kind":"track","reference":r["url"],"videos":[video_fields(i) for i in v if i["id"]==r["id"]],"missing_ids":[] if any(i["id"]==r["id"] for i in v) else [r["id"]],"complete":any(i["id"]==r["id"] for i in v),"scope":"source display only; no audio analysis"}
    if not PLAYLIST_ID.fullmatch(r["id"]):raise ValueError("Invalid playlist ID")
    info=client.get("playlists",{"part":"snippet,contentDetails","id":r["id"]}).get("items",[])
    if not info:raise APIError("Playlist not accessible")
    playlist=next((x for x in info if x.get("id")==r["id"]),None)
    if playlist is None:raise APIError("Playlist response identity mismatch")
    roster=[];token=None;seen=set();limited=False
    while len(roster)<max_items:
        params={"part":"snippet,contentDetails","playlistId":r["id"],"maxResults":min(50,max_items-len(roster))}
        if token:params["pageToken"]=token
        page=client.get("playlistItems",params)
        for item in page.get("items",[])[:max_items-len(roster)]:
            s=item.get("snippet",{});id=item.get("contentDetails",{}).get("videoId") or s.get("resourceId",{}).get("videoId")
            roster.append({"playlist_item_id":item.get("id"),"video_id":id,"position":s.get("position"),"title":s.get("title")})
        token=page.get("nextPageToken")
        if not token:break
        if token in seen:raise APIError("Repeated playlist page token")
        seen.add(token)
    limited=bool(token)
    ids=list(dict.fromkeys(x["video_id"] for x in roster if isinstance(x["video_id"],str) and VIDEO_ID.fullmatch(x["video_id"])))
    result={}
    for start in range(0,len(ids),50):
        batch=ids[start:start+50]
        for item in client.get("videos",{"part":"snippet,contentDetails","id":",".join(batch)}).get("items",[]):
            if item["id"] in batch:result[item["id"]]=video_fields(item)
    missing=[id for id in ids if id not in result]
    return {"source":"YouTube Data API v3","kind":"playlist","reference":r["url"],"playlist_title":playlist.get("snippet",{}).get("title"),"reported_item_count":playlist.get("contentDetails",{}).get("itemCount"),"roster":roster,"videos":[result[id] for id in ids if id in result],"missing_ids":missing,"complete":not limited and not missing and playlist.get("contentDetails",{}).get("itemCount")==len(roster) and all(x["video_id"] in result for x in roster),"limit_reached":limited,"scope":"source display only; no audio analysis"}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("url");p.add_argument("--max-items",type=int,default=500);a=p.parse_args()
    try:print(json.dumps(fetch(Client(load_key()),a.url,a.max_items),ensure_ascii=False,indent=2))
    except (APIError,ValueError) as e:p.exit(2,str(e)+"\n")
    except (OSError,UnicodeError) as e:p.exit(2,"Local credential access failed: "+type(e).__name__+"\n")
if __name__=="__main__":main()
