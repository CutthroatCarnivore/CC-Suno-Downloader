#!/usr/bin/env python3
"""Reference link identification/display only. No streaming-media acquisition or AI ingestion."""
import argparse,json
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from music_style_library import source_id

def identify(url):
    platform,kind,id=source_id(url)
    if platform=="spotify":
        link=f"https://open.spotify.com/{kind}/{id}"
        route="display_only; use independently supplied observations or authorized local source files"
    elif platform=="youtube":
        link=f"https://www.youtube.com/watch?v={id}" if kind=="track" else f"https://www.youtube.com/playlist?list={id}"
        route="display_only; do not download, isolate or aggregate API audiovisual content"
    elif platform=="suno":
        link=f"https://suno.com/{kind}/{id}";route="resolve with authorized cached Suno workflow"
    else:
        link=url;route="manual authorized reference review"
    return {"platform":platform,"kind":kind,"id":id,"url":link,"route":route,"audio_access":"not performed","ai_ingestion_allowed":False}
def display(url):
    r=identify(url)
    if r["platform"]=="spotify" and r["kind"] in ("track","album"):
        endpoint="https://open.spotify.com/oembed"
    elif r["platform"]=="youtube" and r["kind"]=="track":
        endpoint="https://www.youtube.com/oembed"
    else:raise ValueError("No qualified display endpoint for this source")
    # Fixed official endpoint; no arbitrary URLs fetched. No persistence or analysis of returned content.
    with urlopen(Request(endpoint+"?"+urlencode({"url":r["url"],"format":"json"}),headers={"User-Agent":"CC-reference-display/1.0"}),timeout=8) as f:
        d=json.loads(f.read(1048576))
    return {**r,"display_title":d.get("title"),"display_provider":d.get("provider_name"),"scope":"transient display metadata only; not for prompt generation or model ingestion"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("url");p.add_argument("--display",action="store_true");a=p.parse_args()
    print(json.dumps(display(a.url) if a.display else identify(a.url),indent=2))
