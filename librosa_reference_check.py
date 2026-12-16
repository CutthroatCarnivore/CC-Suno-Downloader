#!/usr/bin/env python3
"""Independent librosa tempo check for authorized local audio. No network access."""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from creative_plan import atomic,sha

def analyze_pcm(x,sr=22050):
    import librosa
    if len(x)<sr*4 or not np.isfinite(x).all() or np.max(np.abs(x))<1e-5:raise ValueError("Silent, short or invalid audio")
    hop=512
    onset=librosa.onset.onset_strength(y=x,sr=sr,hop_length=hop)
    bpm,beats=librosa.beat.beat_track(onset_envelope=onset,sr=sr,hop_length=hop)
    times=librosa.frames_to_time(beats,sr=sr,hop_length=hop)
    value=float(np.asarray(bpm).reshape(-1)[0])
    return {"engine":"librosa "+librosa.__version__,"tempo_estimate":round(value,3) if value>0 else None,"beat_count":len(times),"median_beat_interval_seconds":round(float(np.median(np.diff(times))),4) if len(times)>1 else None,"duration_seconds":round(len(x)/sr,3),"scope":"independent beat estimate; octave and meter require review"}

def run(path,seconds=300):
    p=Path(path).resolve(strict=True)
    if not p.is_file() or p.suffix.lower() not in (".wav",".mp3",".flac",".m4a",".ogg",".aiff",".opus") or not 4<=seconds<=300:raise ValueError("Explicit bounded local audio file required")
    h=sha(p);raw=subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe","-threads","1","-i",str(p),"-t",str(seconds),"-vn","-ac","1","-ar","22050","-f","f32le","pipe:1"],capture_output=True,check=True,timeout=45).stdout
    r=analyze_pcm(np.frombuffer(raw,dtype="<f4"))
    if sha(p)!=h:raise ValueError("Source changed")
    return {**r,"source_sha256":h,"max_seconds":seconds}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("file");p.add_argument("--out",required=True);p.add_argument("--seconds",type=int,default=300);a=p.parse_args()
    r=run(a.file,a.seconds);atomic(a.out,r);print(json.dumps(r,indent=2))
