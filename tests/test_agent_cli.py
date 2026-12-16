"""Synthetic tests; no network, browser or real recordings."""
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
    import agent_cli as a
    root = Path(temp)
    id = "12345678-1234-1234-1234-123456789abc"
    folder = root / "Catalog" / "Tracks" / id
    folder.mkdir(parents=True)
    (folder / "meta.json").write_text(json.dumps({"id": id, "title": "Test", "metadata": {"duration": 1}}))
    assert a.plan(id)["missing"] == ["wav", "mp3", "lrc", "track_art"]
    with wave.open(str(folder / "original.wav"), "wb") as w:
        w.setparams((1, 2, 8000, 8000, "NONE", "not compressed"))
        w.writeframes(b"\x00\x00" * 8000)
    (folder / "lyrics.lrc").write_text("[00:00.10]A\n[00:00.50]B\n")
    (folder / "cover.jpeg").write_bytes(b"\xff\xd8\xfffixture")
    assert a.plan(id)["chart_ready"]
    assert a.plan(id)["missing"] == ["mp3"]
    with patch.object(a.subprocess, "check_output", return_value="ffmpeg fixture\n"), patch.object(a.best_picker, "audio_metrics", return_value={"duration": 1, "bpm": 120}) as metrics:
        assert a.analyze(id)["status"] == "cache_miss"
        assert a.analyze(id, compute=True)["status"] == "computed"
        assert a.analyze(id)["status"] == "cache_hit"
        assert metrics.call_count == 1
        assert a.analyze(id, target=180)["status"] == "cache_miss"
        with (folder / "original.wav").open("ab") as f:
            f.write(b"changed")
        assert a.analyze(id)["status"] == "cache_miss"
    (folder / "lyrics.lrc").write_text("[00:00.50]B\n[00:00.10]A\n")
    assert not a.plan(id)["chart_ready"]
    try:
        a.plan("../bad")
        raise AssertionError("invalid UUID accepted")
    except ValueError:
        pass
    album = root / "Catalog" / "Albums" / id
    album.mkdir(parents=True)
    url = "https://suno.com/album/" + id
    art = "https://cdn2.suno.ai/test.jpeg"
    (album / "album.json").write_text(json.dumps({"id": id, "image_url": art}))
    (album / "cover.jpeg").write_bytes(b"\xff\xd8\xfffixture")
    with patch.object(a.server, "webget", return_value=(url, ('<meta content="' + art + '" property="og:image">').encode())) as get:
        assert a.collection_art(url)["status"] == "reused_catalog"
        assert get.call_count == 1
print("Agent CLI synthetic tests passed.")
