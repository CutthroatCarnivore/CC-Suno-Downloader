import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from catalog_repair_priority import rank
base={"pack":"p","song":"same","score":70,"categories":{"sync":100,"grid":100},"flags":[]}
rows=[{**base,"key":"a","difficulty":"Medium"},{**base,"key":"b","difficulty":"Hard","flags":["trill spam"]},{**base,"key":"c","pack":"other","difficulty":"Challenge","categories":{"sync":0,"grid":100}},{**base,"key":"d","difficulty":"Edit"},{**base,"key":"e","difficulty":"Challenge","score":90}]
r=rank({"rows":rows})
assert r["counts"]["groups"]==2 and r["counts"]["records"]==3
assert r["counts"]["actions"]=={"isolated_candidate_review":1,"flag_review":1,"timing_review":1}
try:rank({"rows":rows+[rows[0]]});raise AssertionError("duplicate accepted")
except ValueError:pass
print("Catalog repair priority, exact chart key isolation and review gates passed.")
