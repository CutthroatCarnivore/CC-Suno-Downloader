import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from local_audio_style import measure
sr=16000
x=np.zeros(sr*16)
for i in range(0,len(x),sr//2):
    n=min(1600,len(x)-i);u=np.arange(n)/sr
    x[i:i+n]=.5*np.sin(2*np.pi*110*u)*np.exp(-u*40)
r=measure(x)
assert any(abs(z["bpm"]-120)<1 for z in r["tempo_candidates"])
assert len(r["energy_windows"])==2
try:measure(np.zeros(sr*5));raise AssertionError("Silence accepted")
except ValueError:pass
print("Local PCM tempo candidate and silence tests passed.")
