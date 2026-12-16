import sys,copy,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from native_pattern_probe import SPECS,SCOPE,validate,compare,emit_fixture
r={"scope":SCOPE,"pad_loaded":True,"graph_loaded":True,"patterns":[]}
for seed,sub,count in SPECS:
    notes=[[192+i*(48//sub),i%4] for i in range(count)]
    r["patterns"].append({"seed":seed,"subdivision":sub,"count":count,"first":192,"last":notes[-1][0],"notes":notes,"footing":{"alternating":count-1,"same":0,"other":0,"stepTypes":{"NewArrow":count}}})
assert validate(r)=={"patterns":5,"notes":184,"alternating_transitions":179}
assert compare(r,r)["pass"]
b=copy.deepcopy(r);b["patterns"][0]["notes"][0][1]=3
assert not compare(r,b)["pass"]
b=copy.deepcopy(r);b["patterns"][0]["footing"]["same"]=1
try:validate(b);raise AssertionError("bad footing accepted")
except ValueError:pass
b=copy.deepcopy(r);b["patterns"][0]["notes"][0][0]=193
try:validate(b);raise AssertionError("off-grid note accepted")
except ValueError:pass
print("Synthetic native-pattern receipt tests passed.")

with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)/"synthetic.ssc"
    emit_fixture(r,dest)
    content=dest.read_text()
    assert content.count("#NOTEDATA:;")==5
    assert sum(line.rstrip(",") in ("1000","0100","0010","0001") for line in content.splitlines())==184
    try:emit_fixture(r,dest);raise AssertionError("Existing chart overwritten")
    except FileExistsError:pass
print("Synthetic five-chart serialization checks passed.")
