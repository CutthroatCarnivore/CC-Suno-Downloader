#!/usr/bin/env python3
"""Synthetic Beat This qualification; never transfers catalog audio."""
import argparse,hashlib,json,math,os,struct,time,wave
from pathlib import Path

EXPECTED_MODEL="8c328b45f59d8dd3dff219253ff6a8d6482be57d0133a29140e2febbf8eb8331"
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def fixture(p):
    rate=22050; duration=24
    # Integer-only synthetic pulse train with a four-beat accent and offbeat ticks.
    data=bytearray()
    for i in range(rate*duration):
        beat=i//(rate//2); phase=i%(rate//2)
        kick=(max(0,1600-phase)*((phase%220)-110))//12 if phase<1600 else 0
        hatphase=phase-(rate//4)
        hat=(max(0,300-hatphase)*((hatphase%18)-9))//3 if 0<=hatphase<300 else 0
        value=kick*(2 if beat%4==0 else 1)+hat
        data.extend(struct.pack("<h",max(-32768,min(32767,value))))
    with wave.open(str(p),"wb") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(data)
def validate(r):
    for key in ("beats","downbeats"):
        v=r[key]
        if not v or any(not math.isfinite(t) or not 0<=t<24 for t in v) or any(a>=b for a,b in zip(v,v[1:])):raise ValueError("Invalid "+key)
    if any(min(abs(d-b) for b in r["beats"])>.025 for d in r["downbeats"]):raise ValueError("Downbeat not on detected beat")
    return True
def run(out,checkpoint=None):
    import importlib.metadata as md
    import torch,numpy as np,soundfile as sf
    from beat_this.inference import Audio2Frames
    from beat_this.model.postprocessor import Postprocessor
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    p=out/"fixture.wav";fixture(p)
    torch.set_num_threads(2);torch.set_num_interop_threads(1)
    if not checkpoint:raise ValueError("Provide the verified upstream checkpoint path")
    cp=Path(checkpoint)
    if sha(cp)!=EXPECTED_MODEL:raise ValueError("Checkpoint hash mismatch")
    model=Audio2Frames(checkpoint_path=str(cp),device="cpu")
    audio,sr=sf.read(p,dtype="float32");start=time.monotonic()
    b,d=model(audio,sr);beats,down=Postprocessor(type="minimal")(b,d)
    r={"schema":1,"scope":"synthetic beat inference only","fixture_sha256":sha(p),"model_sha256":sha(cp),"beat_this":md.version("beat-this"),"torch":torch.__version__,"numpy":np.__version__,"beats":beats.tolist(),"downbeats":down.tolist(),"seconds":round(time.monotonic()-start,3)}
    validate(r);(out/"result.json").write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k not in ("beats","downbeats")}|{"beat_count":len(beats),"downbeat_count":len(down)}))
def compare(a,b):
    validate(a);validate(b)
    if any(a[k]!=b[k] for k in ("fixture_sha256","model_sha256","beat_this")):raise ValueError("Fixture/model/code version differs")
    r={}
    for k in ("beats","downbeats"):
        x,y=a[k],b[k];maxerr=max((abs(u-v) for u,v in zip(x,y)),default=0)
        r[k]={"local_count":len(x),"cloud_count":len(y),"maximum_aligned_difference_seconds":round(maxerr,6),"pass":len(x)==len(y) and maxerr<=.021}
    r["pass"]=all(v["pass"] for v in r.values());return r
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out");p.add_argument("--checkpoint");p.add_argument("--compare",nargs=2);a=p.parse_args()
    if a.compare:
        r=compare(*(json.loads(Path(x).read_text()) for x in a.compare));print(json.dumps(r,indent=2));raise SystemExit(0 if r["pass"] else 1)
    run(a.out,a.checkpoint)
