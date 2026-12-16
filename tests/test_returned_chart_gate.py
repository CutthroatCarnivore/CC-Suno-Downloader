import sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from returned_chart_gate import validate,TIERS
t={"bpm":120,"offset":0,"dur":60}
p={"fixture":"hash"};n={"success":True}
c={"slot":"N001","bpm":120,"offset":0,"ga_native_success":True,"presets":{"fixture":{"sha256":"hash"}},"charts":{}}
for d,count,m in zip(TIERS,(16,24,32,48,64),(7,8,9,11,12)):
 c["charts"][d]={"meter":m,"rows":[48+i*12 for i in range(count)],"seq":[i%4 for i in range(count)],"holds":[]}
assert validate(c,t,p,n)["release_ready"] is False
for fn in (lambda x:x.update(bpm=121),lambda x:x["charts"]["Easy"]["rows"].__setitem__(1,49),lambda x:x["charts"]["Easy"]["seq"].__setitem__(1,0),lambda x:x["presets"]["fixture"].update(sha256="wrong")):
 b=copy.deepcopy(c);fn(b)
 try:validate(b,t,p,n);raise AssertionError("Invalid candidate accepted")
 except ValueError:pass
print("Returned chart structural gate tests passed.")
