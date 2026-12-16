"""Offline cache integrity and Scorecard candidate policy tests."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stage_cache as C
import quality_policy as Q

with tempfile.TemporaryDirectory() as t:
    p=Path(t);src=p/"src";src.mkdir();(src/"a").write_text("audio");(src/"maps").mkdir();(src/"maps"/"b").write_text("map")
    k={"id":"fixture","source_sha256":"one","engine":"test"}
    e=C.publish(p/"cache",k,src,["a","maps"])
    assert C.inspect(e,k)=={"a":C.sha(src/"a"),"maps/b":C.sha(src/"maps"/"b")}
    assert C.restore(p/"cache",k,p/"restored")
    assert (p/"restored/maps/b").read_text()=="map"
    assert not C.restore(p/"cache",{**k,"engine":"new"},p/"miss")
    (p/"restored/a").write_text("conflict")
    try:
        C.restore(p/"cache",k,p/"restored")
        raise AssertionError("conflict overwritten")
    except ValueError:pass
    (e/"a").write_text("corrupt")
    assert not C.restore(p/"cache",k,p/"broken")
    try:
        C.publish(p/"cache",k,src,["a","maps"])
        raise AssertionError("corrupt cache accepted")
    except ValueError:pass
    try:
        C.publish(p/"cache",{**k,"engine":"new"},src,["../escape"])
        raise AssertionError("unsafe path accepted")
    except ValueError:pass

a={"score":84,"meter":10,"flags":[],"categories":{"sync":100,"grid":100,"gaps":100,"density":98,"stream":95,"fresh":55,"follow":60,"variety":80}}
b={**a,"score":90,"categories":{**a["categories"],"fresh":85}}
assert Q.choose(a,b)[0]
assert not Q.choose(a,{**b,"categories":{**b["categories"],"sync":99}})[0]
assert not Q.choose(a,{**b,"meter":11})[0]
assert not Q.choose(a,{**b,"flags":["new problem"]})[0]
assert not Q.choose(a,{**b,"score":84})[0]
assert "fresh" in Q.review({"charts":{"Hard":a}})["Hard"]["weak_categories"]
print("Stage cache integrity and quality policy tests passed.")
