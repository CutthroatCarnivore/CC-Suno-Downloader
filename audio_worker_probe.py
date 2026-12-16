#!/usr/bin/env python3
"""Synthetic audio runtime qualification; compares decoded PCM, not container bytes."""
import argparse,hashlib,json,math,struct,subprocess,tempfile,wave
from pathlib import Path

def digest(b):return hashlib.sha256(b).hexdigest()
def fixture(path):
    # Integer-only waveform; exact same bytes on every architecture.
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000)
        w.writeframes(b"".join(struct.pack("<h",((i%120)-60)*200) for i in range(24000)))
def probe():
    with tempfile.TemporaryDirectory() as t:
        src=Path(t)/"fixture.wav";out=Path(t)/"normalized.wav";fixture(src)
        # Channel normalization without resampling: bit-exact qualification of the PCM path.
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(src),"-ac","2","-ar","24000","-c:a","pcm_s16le",str(out)],check=True)
        with wave.open(str(out),"rb") as w:
            frames=w.readframes(w.getnframes());params={"channels":w.getnchannels(),"rate":w.getframerate(),"frames":w.getnframes(),"width":w.getsampwidth()}
        return {"schema":1,"scope":"synthetic PCM channel normalization only","input_sha256":digest(src.read_bytes()),"pcm_sha256":digest(frames),"params":params,"ffmpeg":subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0]}
def verify(other):
    mine=probe()
    return all(mine[k]==other.get(k) for k in ("schema","scope","input_sha256","pcm_sha256","params"))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out");p.add_argument("--verify");a=p.parse_args()
    if a.verify:
        ok=verify(json.loads(Path(a.verify).read_text()));print("verified" if ok else "mismatch");raise SystemExit(0 if ok else 1)
    r=probe();text=json.dumps(r,indent=2)
    if a.out:Path(a.out).write_text(text+"\n")
    print(text)
