import sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from worker_bundle import prepare,run,verify
d=prepare("lyrics",{"lyrics":"[Verse]\nA line\n[End]","cliches":[]},"synthetic")
r=run(d);assert verify(d,r)
bad=copy.deepcopy(r);bad["result"]["lines"]=99;assert not verify(d,bad)
bad=copy.deepcopy(d);bad["input"]["lyrics"]="changed"
try:run(bad);raise AssertionError("changed input accepted")
except ValueError:pass
print("Portable worker bundle integrity tests passed.")
