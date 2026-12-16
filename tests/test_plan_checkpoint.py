import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from plan_checkpoint import load,save
with tempfile.TemporaryDirectory() as t:
 p=Path(t);k={"source":"hash","tier":"Easy","prior":"hash","seed":7};r={"rows":[0,48,96],"value":42.0}
 assert load(p,k) is None
 f=save(p,k,r);assert load(p,k)==r and save(p,k,r)==f
 assert load(p,{**k,"seed":8}) is None
 try:save(p,k,{"rows":[]});raise AssertionError("changed result accepted")
 except ValueError:pass
 f.write_text("{}")
 try:load(p,k);raise AssertionError("corrupt checkpoint accepted")
 except (ValueError,KeyError):pass
print("Plan checkpoint integrity and dependency tests passed.")
