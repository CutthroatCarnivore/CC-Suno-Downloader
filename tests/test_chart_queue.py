"""Offline queue regression tests using synthetic fixtures."""
import json
import os
from pathlib import Path
import sys
import tempfile
import wave
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

with tempfile.TemporaryDirectory() as temp:
    os.environ["CC_SUNO_DATA"] = temp
    import chart_queue as q
    root = Path(temp)
    id = "12345678-1234-1234-1234-123456789abc"
    data = {"url": "https://suno.com/album/" + id, "kind": "album", "tracks": [{"id": id, "title": "Fixture", "duration": 1}]}
    for bad in (None, 2):
        try:
            q.prepare(data, expected_count=bad)
            raise AssertionError("unverified or mismatched count accepted")
        except ValueError:
            pass
    job = q.prepare(data, expected_count=1)
    assert q.prepare(data, ids=[id]) == job
    assert q.status(job)["states"][0]["status"] == "pending"
    assert q.run(job, limit=0)["states"][0]["status"] == "pending"
    assert q.run(job)["states"][0]["status"] == "missing_assets"
    folder = root / "Catalog" / "Tracks" / id
    folder.mkdir(parents=True)
    (folder / "meta.json").write_text(json.dumps({"id": id, "title": "Fixture", "metadata": {"duration": 1}}))
    with wave.open(str(folder / "original.wav"), "wb") as w:
        w.setparams((1, 2, 8000, 8000, "NONE", "not compressed"))
        w.writeframes(b"\x00\x00" * 8000)
    (folder / "lyrics.lrc").write_text("[00:00.10]A\n[00:00.50]B\n")
    (folder / "cover.jpeg").write_bytes(b"\xff\xd8\xfffixture")
    adapter = root / "adapter.py"
    adapter.write_text("#!/usr/bin/env python3\nimport json,sys,pathlib\nr=json.load(open(sys.argv[1]));p=pathlib.Path(r['stage_directory'])/'report.json';p.write_text('{}');print(json.dumps({'id':r['id'],'status':'staged_review','report':str(p)}))\n")
    adapter.chmod(0o700)
    with patch.object(q.assets, "analyze", return_value={"status": "cache_hit"}) as analyze:
        assert q.run(job)["states"][0]["status"] == "ready_for_adapter"
        first = q.run(job, adapter=adapter)["states"][0]
        assert first["status"] == "staged_review"
        calls = analyze.call_count
        assert q.run(job, adapter=adapter)["states"][0] == first
        assert analyze.call_count == calls
        Path(first["stage_report"]["path"]).write_text("changed")
        q.run(job, adapter=adapter)
        assert analyze.call_count == calls + 1
        with (folder / "original.wav").open("ab") as f:
            f.write(b"changed")
        q.run(job, adapter=adapter)
        assert analyze.call_count == calls + 2
    with q.lock(job / ".lock"):
        try:
            q.run(job)
            raise AssertionError("second worker acquired lock")
        except RuntimeError:
            pass
print("Portable chart queue regression tests passed.")
