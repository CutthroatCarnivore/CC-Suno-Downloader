#!/usr/bin/env python3
"""Pinned MIT upstream feature extraction with bounded local segments and private receipts."""
import argparse,hashlib,importlib.util,json,math,subprocess,time
from pathlib import Path
import numpy as np
from creative_plan import atomic,read,sha
BASE=Path(__file__).resolve().parent/"vendor/music_analyzer_features"
def engine():
    m=read(BASE/"UPSTREAM.json")
    for n,h in m["files"].items():
        if sha(BASE/n)!=h:raise ValueError("Upstream module integrity failure")
    import librosa
    return {"upstream":m["commit"],"module_sha256":m["files"]["audio_features.py"],"librosa":librosa.__version__,"numpy":np.__version__}
def module():
    spec=importlib.util.spec_from_file_location("reviewed_music_features",BASE/"audio_features.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m
def clean(v):
    if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
    if isinstance(v,list):return [clean(x) for x in v]
    if isinstance(v,float) and not math.isfinite(v):return None
    return v
def run(file,seconds=30):
    p=Path(file).resolve(strict=True)
    if not p.is_file() or p.suffix.lower() not in (".mp3",".wav",".flac",".m4a",".ogg",".aiff",".opus") or not 8<=seconds<=60:raise ValueError("Explicit local audio file and 8–60-second sample required")
    h=sha(p);e=engine();m=module();sr=22050
    duration=float(subprocess.check_output(["ffprobe","-v","error","-protocol_whitelist","file,pipe","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(p)],text=True,timeout=15))
    if not math.isfinite(duration) or duration<8:raise ValueError("Invalid audio duration")
    start=max(0,(duration-min(seconds,duration))/2)
    raw=subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe","-threads","1","-ss",str(start),"-i",str(p),"-t",str(seconds),"-vn","-ac","1","-ar",str(sr),"-f","f32le","pipe:1"],capture_output=True,check=True,timeout=30).stdout
    y=np.frombuffer(raw,dtype="<f4")
    if len(y)<sr*4 or not np.isfinite(y).all() or np.max(np.abs(y))<1e-5:raise ValueError("Invalid or silent sample")
    t=time.monotonic();f=clean(m.extract_all_features(y,sr))
    if sha(p)!=h:raise ValueError("Audio changed")
    return {"schema":1,"source_sha256":h,"engine":e,"sample_start_seconds":round(start,3),"sample_seconds":round(len(y)/sr,3),"full_duration_seconds":round(duration,3),"features":f,"seconds":round(time.monotonic()-t,3),"scope":"center excerpt only; upstream signal estimates, confidence values are heuristics not probabilities; no model-derived genre or instrument claims"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("file");p.add_argument("--out",required=True);p.add_argument("--seconds",type=int,default=30);a=p.parse_args()
    r=run(a.file,a.seconds);atomic(a.out,r);print(json.dumps({k:r[k] for k in ("engine","sample_seconds","features","seconds","scope")},indent=2,allow_nan=False))
