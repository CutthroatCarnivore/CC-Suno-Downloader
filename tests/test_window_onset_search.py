import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from window_onset_search import optimize
rows=[0,36,72,108,144,192]
hits=[i in (2,5,8,12,16) for i in range(17)]
r=optimize(rows,hits,stream_gap=48)
assert r["proposal"]["onset_share"]>r["baseline"]["onset_share"]
assert r["rows"][0]==0 and r["rows"][-1]==192 and len(r["rows"])==len(rows)
assert r==optimize(rows,hits,stream_gap=48)
assert optimize(rows,[True]*17,stream_gap=48)["moved"]==0
try:optimize([0,25,48],hits);raise AssertionError("off-grid accepted")
except ValueError:pass
print("Coordinated onset search, reproducibility, endpoint/coverage/stream preservation tests passed.")
