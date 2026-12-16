#!/usr/bin/env python3
"""Measure authorized local audio only. No URL downloading or instrument/genre guesses."""
import argparse, hashlib, json, math, subprocess
from pathlib import Path
import numpy as np
from creative_plan import atomic,sha
SR=16000; HOP=160; N=2048
def measure(x,sr=SR):
    x=np.asarray(x,dtype=np.float32)
    if sr!=SR or len(x)<sr*4 or not np.isfinite(x).all():raise ValueError("Need >=4 seconds of finite 16 kHz mono PCM")
    if np.max(np.abs(x))<1e-5:raise ValueError("Silent audio")
    frames=np.lib.stride_tricks.sliding_window_view(x,N)[::HOP]
    sp=np.abs(np.fft.rfft(frames*np.hanning(N),axis=1))
    freq=np.fft.rfftfreq(N,1/sr);power=sp**2
    centroid=(sp@freq)/np.maximum(sp.sum(axis=1),1e-12)
    band=(freq>=35)&(freq<180);low=power[:,band].sum(axis=1)
    flux=np.maximum(0,np.diff(np.log1p(low)));flux-=flux.mean()
    ac=np.correlate(flux,flux,mode="full")[len(flux)-1:] if len(flux)<5000 else np.fft.irfft(abs(np.fft.rfft(flux,n=2*len(flux)))**2)[:len(flux)]
    ac=ac/max(float(ac[0]),1e-12)
    candidates=[]
    for lag in range(24,151):
        if ac[lag]>=ac[lag-1] and ac[lag]>=ac[lag+1] and ac[lag]>.08:
            candidates.append({"bpm":round(6000/lag,2),"recurrence":round(float(ac[lag]),4)})
    candidates=sorted(candidates,key=lambda r:-r["recurrence"])[:5]
    # Aggregate harmonic pitch-class energy. Approximate mixed-audio key, not a chord transcription.
    chroma=np.zeros(12);bins=np.where((freq>=100)&(freq<=1800))[0]
    pcs=np.rint(69+12*np.log2(freq[bins]/440)).astype(int)%12
    for i in range(12):chroma[i]=power[:,bins[pcs==i]].sum()
    chroma=np.sqrt(chroma)
    major=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
    minor=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
    names="C C# D D# E F F# G G# A A# B".split()
    keys=[]
    if np.std(chroma)>1e-8:
        for mode,profile in (("major",major),("minor",minor)):
            for i,name in enumerate(names):
                keys.append({"key":name+" "+mode,"correlation":round(float(np.corrcoef(chroma,np.roll(profile,i))[0,1]),4)})
    keys.sort(key=lambda a:-a["correlation"])
    secs=len(x)/sr
    energy=[]
    for start in range(0,len(x),sr*8):
        seg=x[start:start+sr*8]
        energy.append({"start_seconds":start/sr,"end_seconds":min(secs,(start+len(seg))/sr),"rms_dbfs":round(20*math.log10(max(1e-9,float(np.sqrt(np.mean(seg**2))))),2)})
    return {"scope":"local PCM measurements; tempo and key candidates are estimates; no listening or genre/instrument recognition",
      "duration_seconds":round(secs,3),"tempo_candidates":candidates,"key_candidates":keys[:3],
      "median_spectral_centroid_hz":round(float(np.median(centroid)),1),
      "low_band_energy_fraction":round(float(low.sum()/max(power.sum(),1e-12)),4),
      "energy_windows":energy,"requires_review":["tempo octave ambiguity","mixed-audio key","arrangement and instrumentation"]}
def run(path,max_seconds=300):
    p=Path(path).resolve(strict=True)
    if not p.is_file() or not 4<=max_seconds<=300:raise ValueError("Local file and bounded duration required")
    h=sha(p)
    out=subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe","-threads","1","-i",str(p),"-t",str(max_seconds),"-vn","-ac","1","-ar",str(SR),"-f","f32le","pipe:1"],capture_output=True,check=True,timeout=45).stdout
    r=measure(np.frombuffer(out,dtype="<f4"));assert sha(p)==h
    r.update(source_sha256=h,max_seconds=max_seconds,analysis_truncated_at_limit=r["duration_seconds"]>=max_seconds-.01)
    return r
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("file");p.add_argument("--out",required=True);p.add_argument("--max-seconds",type=int,default=300);a=p.parse_args()
    r=run(a.file,a.max_seconds);atomic(a.out,r);print(json.dumps({k:v for k,v in r.items() if k!="energy_windows"},indent=2))
