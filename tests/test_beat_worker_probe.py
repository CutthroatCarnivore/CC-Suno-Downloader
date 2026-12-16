import copy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from beat_worker_probe import compare,validate
a={"fixture_sha256":"fixture","model_sha256":"model","beat_this":"1.1.0","beats":[0.5,1.,1.5,2.],"downbeats":[0.5]}
assert compare(a,a)["pass"]
b=copy.deepcopy(a);b["beats"][1]=1.04
assert not compare(a,b)["pass"]
try:validate({**a,"beats":[1.,.5]});raise AssertionError("unordered beats")
except ValueError:pass
try:compare(a,{**a,"model_sha256":"changed"});raise AssertionError("wrong model")
except ValueError:pass
print("Beat runtime receipt comparison tests passed.")
