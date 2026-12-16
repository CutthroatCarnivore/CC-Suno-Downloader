#!/usr/bin/env python3
"""Convert independently authorized musical metadata into revisioned Suno drafts."""
import argparse,json
from creative_plan import read
from music_style_library import analyze,update

ALLOWED=("owner_source_metadata","licensed_independent_metadata","user_observations","authorized_audio_analysis")
FIELDS=("genre","rhythm","instrumentation","vocals","arrangement","production","mood","bpm","key")

def convert_metadata_to_prompt(row,profile):
    # Source identity is separate from the origin of musical observations.
    if row.get("basis") not in ALLOWED or not row.get("provenance") or row.get("source")=="YouTube Data API v3":
        raise ValueError("Independent musical evidence and provenance required; API display is separate")
    observations={k:row["musical_metadata"][k] for k in FIELDS if k in row["musical_metadata"]}
    record={"url":row["url"],"title":row["title"],"observations":observations,"exclude":row.get("exclude",[]),"evidence":[{"source":row["provenance"],"method":"user_description" if row["basis"]=="user_observations" else "metadata"}]}
    p=analyze(record,profile)
    p["metadata_basis"]=row["basis"]
    return p

def import_metadata(rows,profile,library):
    if not isinstance(rows,list):rows=[rows]
    return update(library,[convert_metadata_to_prompt(r,profile) for r in rows])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("input","profile","library"):p.add_argument("--"+k,required=True)
    a=p.parse_args();print(json.dumps(import_metadata(read(a.input),read(a.profile),a.library),indent=2))
