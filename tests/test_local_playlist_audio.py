import sys,tempfile,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from local_playlist_audio import run,m3u,scoped_file
with tempfile.TemporaryDirectory() as t:
 p=Path(t);root=p/"audio";root.mkdir()
 sr=16000;x=np.zeros(sr*8)
 for i in range(0,len(x),sr//2):
    u=np.arange(1600)/sr;x[i:i+1600]=.5*np.sin(2*np.pi*110*u)*np.exp(-u*40)
 with wave.open(str(root/"test.wav"),"wb") as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((x*32767).astype("<i2").tobytes())
 r={"title":"Fixture","tracks":[{"id":"1","file":"test.wav"},{"id":"1","file":"test.wav"},{"id":"2","file":"test.wav"},{"id":"3","file":"missing.wav"}]}
 a=run(r,root,p/"out");assert a["measured"]==2 and a["unique_ids"]==3 and a["computed"]==1 and a["cache_hits"]==1 and a["summary"]["unique_audio_files"]==1
 b=run(r,root,p/"out");assert b["computed"]==0 and b["cache_hits"]==2
 l=root/"test.m3u";l.write_text("#EXTM3U\ntest.wav\n");assert m3u(l,root)["tracks"][0]["file"]=="test.wav"
 l.write_text("https://example.com/test.mp3")
 try:m3u(l,root);raise AssertionError("Remote URL accepted")
 except ValueError:pass
 try:scoped_file(root,"../escape.wav");raise AssertionError("Unsafe path accepted")
 except ValueError:pass
print("Local playlist audio scope, duplicate, missing track, and warm-cache tests passed.")
