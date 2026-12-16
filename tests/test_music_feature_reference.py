import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from music_feature_reference import clean
from creative_plan import read,sha
from music_feature_reference import BASE
m=read(BASE/"UPSTREAM.json")
assert m["license"]=="MIT" and len(m["commit"])==40
assert all(sha(BASE/n)==h for n,h in m["files"].items())
assert clean({"bad":float("nan"),"values":[float("inf"),2.0]})=={"bad":None,"values":[None,2.0]}
print("Pinned upstream feature source integrity and nonfinite evidence tests passed.")
