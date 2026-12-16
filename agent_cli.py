#!/usr/bin/env python3
"""Local, JSON-speaking chart asset planner and analysis cache for authorized Suno exports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.parse
import uuid
import wave

import server
import best_picker

SCHEMA = 1
CDN = {"cdn1.suno.ai", "cdn2.suno.ai", "cdn.suno.ai"}


def exact_id(value):
    if str(uuid.UUID(value)) != value:
        raise ValueError("Use an exact lowercase Suno UUID")
    return value


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def image_type(data):
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def valid_art(path):
    try:
        with path.open("rb") as f:
            return bool(image_type(f.read(12)))
    except OSError:
        return False


def duration(path):
    if not path.is_file():
        return None
    try:
        if path.suffix.lower() == ".wav":
            with wave.open(str(path)) as w:
                return w.getnframes() / w.getframerate()
        return float(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(path)
        ], text=True, timeout=15))
    except (OSError, ValueError, wave.Error, EOFError, subprocess.SubprocessError):
        return None


def plan(song_id, expected=None, title=None):
    song_id = exact_id(song_id)
    folder = server.BASE / "Catalog" / "Tracks" / song_id
    meta_file = folder / "meta.json"
    if meta_file.is_file():
        meta = read_json(meta_file)
        if meta.get("id") != song_id:
            raise ValueError("Catalog metadata UUID mismatch")
        title = meta.get("title") or title
        expected = (meta.get("metadata", {}).get("duration") or meta.get("duration") or expected)
    if expected is None or not 0 < float(expected) < 86400:
        raise ValueError("Verified source duration required; use --duration if catalog metadata is missing")
    expected = float(expected)
    exports = server.BASE / "Downloads-work"
    stage = server.BASE / "ChartAssets" / song_id
    stem = server.safe(title or "Untitled") + " [" + song_id[:8] + "]"

    def pick(paths, check):
        for path in paths:
            if check(path):
                return str(path)
        return None

    def audio(path):
        seconds = duration(path)
        return seconds is not None and abs(seconds - expected) <= 0.75

    assets = {
        "wav": pick([exports / (song_id + ".wav"), folder / "original.wav", stage / (stem + ".wav")], audio),
        "mp3": pick([folder / "original.mp3", exports / (song_id + ".mp3")], audio),
        "lrc": pick([folder / "lyrics.lrc", exports / (song_id + ".lrc"), stage / (stem + ".lrc")],
                    lambda p: server.export_helpers.lrc_ok(server, p, {"duration": expected})),
        "track_art": pick([folder / "cover.jpeg", folder / "cover.png",
                           *[stage / (stem + ext) for ext in (".jpg", ".png", ".webp")]], valid_art),
    }
    return {"id": song_id, "title": title, "expected_duration": expected, "assets": assets,
            "missing": [k for k, v in assets.items() if v is None],
            "chart_ready": bool((assets["wav"] or assets["mp3"]) and assets["lrc"] and assets["track_art"]),
            "verification": "Header, duration, LRC ordering and image signature only; verify full decode and provenance before charting."}


def analyze(song_id, expected=None, target=None, compute=False):
    p = plan(song_id, expected)
    src = p["assets"]["mp3"] or p["assets"]["wav"]
    if not src:
        raise ValueError("No verified exact-ID audio available")
    if target is not None and not 60 <= target <= 230:
        raise ValueError("Target tempo must be between 60 and 230 BPM")
    source = Path(src)
    key = {"schema": SCHEMA, "id": song_id, "source_sha256": digest(source),
           "engine_sha256": digest(Path(best_picker.__file__)),
           "ffmpeg": subprocess.check_output(["ffmpeg", "-version"], text=True, timeout=10).splitlines()[0],
           "target_bpm": target}
    cache_key = hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()
    cache = server.BASE / "ChartAssets" / "analysis-cache" / song_id / (cache_key + ".json")
    if cache.is_file():
        old = read_json(cache)
        if old.get("key") == key and abs(old["metrics"]["duration"] - p["expected_duration"]) <= 0.75:
            return {**old, "status": "cache_hit"}
    if not compute:
        return {"status": "cache_miss", "key": key}
    metrics = best_picker.audio_metrics(source, target)
    if abs(metrics["duration"] - p["expected_duration"]) > 0.75:
        raise ValueError("Decoded duration differs from verified recording duration")
    if digest(source) != key["source_sha256"] or digest(Path(best_picker.__file__)) != key["engine_sha256"]:
        raise ValueError("Source or engine changed during analysis")
    result = {"key": key, "metrics": metrics, "scope": "Source audio hints, not final timing or chart QC"}
    write_json(cache, result)
    return {**result, "status": "computed"}


def collection_art(url, fetch=False):
    final, raw = server.webget(url, server.SUNO, 12000000)
    parts = urllib.parse.urlsplit(final).path.strip("/").split("/")
    if len(parts) != 2 or parts[0] not in ("album", "playlist"):
        raise ValueError("Use a Suno album or playlist URL")
    kind, song_id = parts
    exact_id(song_id)
    import html
    from html.parser import HTMLParser

    class Meta(HTMLParser):
        art = None
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "meta" and attrs.get("property") == "og:image":
                self.art = attrs.get("content")

    parser = Meta()
    parser.feed(raw.decode("utf-8", "replace"))
    if not parser.art:
        raise ValueError("No current collection cover exposed")
    art = html.unescape(parser.art)
    u = urllib.parse.urlsplit(art)
    if u.scheme != "https" or u.hostname not in CDN or u.username or u.password:
        raise ValueError("Unexpected artwork origin")
    folder = server.BASE / "Catalog" / ("Albums" if kind == "album" else "Playlists") / song_id
    meta = folder / (kind + ".json")
    cached = folder / "cover.jpeg"
    if meta.is_file():
        data = read_json(meta)
        if data.get("id") == song_id and str(data.get("image_url", "")).split("?")[0] == art.split("?")[0] and valid_art(cached):
            return {"id": song_id, "art_url": art, "path": str(cached), "status": "reused_catalog"}
    if not fetch:
        return {"id": song_id, "art_url": art, "status": "missing_or_stale_catalog"}
    _, body = server.webget(art, CDN, 15000000)
    ext = image_type(body)
    if not ext:
        raise ValueError("Unsupported image signature")
    path = server.BASE / "ChartAssets" / "collections" / song_id / (hashlib.sha256(body).hexdigest() + ext)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        try:
            with path.open("xb") as f:
                f.write(body)
        except FileExistsError:
            pass
    return {"id": song_id, "art_url": art, "path": str(path), "status": "available"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("inspect")
    q.add_argument("url")
    q = sub.add_parser("plan")
    q.add_argument("id")
    q.add_argument("--duration", type=float)
    q.add_argument("--title")
    q = sub.add_parser("analyze")
    q.add_argument("id")
    q.add_argument("--duration", type=float)
    q.add_argument("--target-bpm", type=float)
    q.add_argument("--compute", action="store_true")
    q = sub.add_parser("collection-art")
    q.add_argument("url")
    q.add_argument("--fetch", action="store_true")
    a = p.parse_args()
    try:
        if a.command == "inspect":
            data = server.resolve(a.url)
        elif a.command == "plan":
            data = plan(a.id, a.duration, a.title)
        elif a.command == "analyze":
            data = analyze(a.id, a.duration, a.target_bpm, a.compute)
        else:
            data = collection_art(a.url, a.fetch)
        print(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as e:
        print(json.dumps({"status": "blocked", "reason": str(e)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
