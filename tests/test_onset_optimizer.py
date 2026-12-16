"""Offline constrained onset optimizer tests."""
import sys,random,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from onset_optimizer import optimize
h=[False]*20
for i in (0,3,6):h[i]=True
assert optimize([0,24,72],h)["rows"]==[0,36,72]
assert optimize([0,12,48],[True]*20)["moved"]==0
# A shift must not cross measure boundaries or reduce dense-run coverage.
for seed in range(100):
    r=random.Random(seed)
    h=[r.random()<.4 for _ in range(160)]
    rows=sorted(r.sample(range(1,159),60));rows=[x*12 for x in rows]
    v=optimize(rows,h)
    z=v["rows"]
    assert len(z)==len(rows) and z[0]==rows[0] and z[-1]==rows[-1]
    assert all(a<b for a,b in zip(z,z[1:]))
    assert collections.Counter(x//192 for x in rows)==collections.Counter(x//192 for x in z)
    assert all(abs(a-b)<=12 for a,b in zip(rows,z))
    assert v["actual_hits_after"]>=v["actual_hits_before"]
    gaps=lambda s:[b-a for a,b in zip(s,s[1:])]
    assert max(gaps(z))<=max(gaps(rows))
    assert sum(g<=12 for g in gaps(z))>=sum(g<=12 for g in gaps(rows))
    assert sum(g for g in gaps(z) if g<=48)>=sum(g for g in gaps(rows) if g<=48)
try:
    optimize([0,13,48],h)
    raise AssertionError("off-grid input accepted")
except ValueError:pass
print("Constrained onset optimizer tests passed (100 randomized cases).")
