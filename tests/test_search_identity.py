import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from search_identity import environment_reads,search_context,checkpoint_identity
from plan_checkpoint import digest,save,load
assert environment_reads('import os\nx=os.environ.get("SALT","0")\ny=os.environ["WEIGHT"]')=={"SALT","WEIGHT"}
try:environment_reads('os.environ.get(key)');raise AssertionError("dynamic read accepted")
except ValueError:pass
with tempfile.TemporaryDirectory() as t:
 p=Path(t);s=p/"search.py";s.write_text('import os\ns=os.environ.get("LADDER_SALT","0")\nw=os.environ["LADDER_W"]')
 a=search_context([s],{"LADDER_W":"20000"})
 b=search_context([s],{"LADDER_W":"40000","LADDER_SALT":"1"})
 prior={"Medium":[48,96]}
 def identity(context):return checkpoint_identity("native","Hard",prior,{"lo":10},4,5000,8,context)
 old=identity(a);new=identity(b);assert digest(old)!=digest(new)
 save(p,old,{"rows":[48,96]});assert load(p,new) is None
 prior["Medium"].append(144);assert old["prior"]["Medium"]==[48,96]
 assert load(p,old)=={"rows":[48,96]}
print("Search identity, ladder retry isolation and mutable prior-plan tests passed.")

# A derived identity exported for child workers is not itself a search input.
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/"planner.py";p.write_text('import os\nx=os.environ.get("CC_PLAN_CACHE_KEY")\ny=os.environ.get("LADDER_SALT","0")')
 assert search_context([p],{"LADDER_SALT":"0"})==search_context([p],{"LADDER_SALT":"0","CC_PLAN_CACHE_KEY":"derived"})
print("Derived cache key exclusion verified.")
