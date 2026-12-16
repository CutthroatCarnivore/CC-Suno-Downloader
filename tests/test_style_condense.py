import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from style_condense import condense
x="first complete clause; "+"long clause "*100+"; final clause"
r=condense(x,100)
assert r["style"]=="first complete clause; final clause" and r["review_required"] and len(r["omitted"])==1
assert condense("short")["review_required"] is False
try:condense("x"*1001);raise AssertionError("silently truncated")
except ValueError:pass
print("Loss-aware style condensation tests passed.")
