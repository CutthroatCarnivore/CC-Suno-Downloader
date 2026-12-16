import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from metric_audit import priorities,timing_summary
a=priorities([{"id":"a","metrics":{"follow":.8}},{"id":"b","metrics":{"follow":.3}},{"id":"c","metrics":{"offgrid":1}},{"id":"d","metrics":{}}])
assert a["count"]==4 and a["missing_follow"]==2
assert [x["id"] for x in a["rows"]]==["c","b","a","d"]
assert "low measured onset fraction" in a["rows"][1]["concerns"]
m=timing_summary([{"stage":"beats","seconds":3,"cache_hit":False},{"stage":"beats","seconds":.2,"cache_hit":True}])
assert m["beats"]["hits"]["mean_seconds"]==.2
print("Stored-metric and performance audit tests passed.")
