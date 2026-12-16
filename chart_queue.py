#!/usr/bin/env python3
"""Portable, resumable chart-asset queue. A separately configured local adapter may stage charts."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import agent_cli as assets

SCHEMA = 1
FINISHED = {"staged_review", "staged_verified"}


@contextmanager
def lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Queue or recording already locked")
        yield


def prepare(data, ids=None, expected_count=None):
    rows = data.get("tracks", [])
    by_id = {assets.exact_id(t["id"]): t for t in rows}
    if not rows or len(rows) != len(by_id):
        raise ValueError("Empty or duplicate recording roster")
    selected = [assets.exact_id(i) for i in ids] if ids else list(by_id)
    if not selected or len(set(selected)) != len(selected) or not set(selected) <= set(by_id):
        raise ValueError("Approved IDs must be unique and present in the inspected roster")
    if data["kind"] != "song" and not ids and expected_count is None:
        raise ValueError("Verify collection count/order independently, then supply --expected-count or explicit --ids")
    if expected_count is not None and len(selected) != expected_count:
        raise ValueError("Roster count mismatch; verify pagination")
    identity = {"schema": SCHEMA, "url": data["url"], "ids": selected}
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:24]
    job = assets.server.BASE / "ChartAssets" / "queue" / key
    with lock(job / ".lock"):
        manifest = job / "queue.json"
        if not manifest.exists():
            assets.write_json(manifest, {**identity, "tracks": [by_id[i] for i in selected], "created": time.time()})
    return job


def fingerprint(plan):
    return {key: assets.digest(Path(path)) for key, path in plan["assets"].items() if path}


def adapter_identity(adapter):
    if not adapter:
        return None
    adapter = Path(adapter).expanduser().resolve(strict=True)
    if not adapter.is_file():
        raise ValueError("Adapter must be a local executable file")
    return {"path": str(adapter), "sha256": assets.digest(adapter)}


def state_path(job, id):
    return job / "states" / (assets.exact_id(id) + ".json")


def run(job, compute=False, adapter=None, limit=None):
    """Run one item at a time; never acquire audio or install/publish charts."""
    job = Path(job).resolve(strict=True)
    base = (assets.server.BASE / "ChartAssets" / "queue").resolve()
    if job.parent != base:
        raise ValueError("Job must be inside the configured queue root")
    if limit is not None and limit < 0:
        raise ValueError("Limit must be nonnegative")
    manifest = assets.read_json(job / "queue.json")
    if manifest.get("schema") != SCHEMA:
        raise ValueError("Unsupported queue schema")
    aid = adapter_identity(adapter)
    attempted = 0
    with lock(job / ".lock"):
        for track in manifest["tracks"]:
            id = assets.exact_id(track["id"])
            dst = state_path(job, id)
            try:
                with lock(base / "recording-locks" / (id + ".lock")):
                    plan = assets.plan(id, track.get("duration"), track.get("title"))
                    fp = fingerprint(plan)
                    old = assets.read_json(dst) if dst.exists() else {}
                    if old.get("fingerprint") == fp and old.get("adapter") == aid and old.get("status") in FINISHED:
                        # The adapter must return the verified stage report path and its digest.
                        report = old.get("stage_report", {})
                        path = Path(report.get("path", ""))
                        if path.is_file() and assets.digest(path) == report.get("sha256"):
                            continue
                    if limit is not None and attempted >= limit:
                        break
                    attempted += 1
                    state = {"id": id, "plan": plan, "fingerprint": fp, "adapter": aid, "updated": time.time()}
                    if not plan["chart_ready"]:
                        state["status"] = "missing_assets"
                    else:
                        # Cache lookup may fail if ffmpeg is absent. The plan remains valid.
                        try:
                            state["analysis"] = assets.analyze(id, track.get("duration"), compute=compute)
                        except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as e:
                            state["analysis"] = {"status": "unavailable", "reason": str(e)}
                        state["status"] = "ready_for_adapter"
                        if aid:
                            assets.write_json(dst, state)
                            request = job / "requests" / (id + ".json")
                            outdir = job / "stage" / id
                            outdir.mkdir(parents=True, exist_ok=True)
                            assets.write_json(request, {"schema": SCHEMA, "id": id, "assets": plan["assets"], "fingerprint": fp, "analysis": state["analysis"], "stage_directory": str(outdir)})
                            result = subprocess.run([aid["path"], str(request)], capture_output=True, text=True, check=True, timeout=3600)
                            response = json.loads(result.stdout)
                            if response.get("id") != id or response.get("status") not in FINISHED:
                                raise ValueError("Adapter must report matching ID and staged_review/staged_verified")
                            report = Path(response["report"]).resolve(strict=True)
                            if not report.is_relative_to(outdir.resolve()) or not report.is_file():
                                raise ValueError("Adapter report must be a file inside its stage directory")
                            if fingerprint(plan) != fp or adapter_identity(adapter) != aid:
                                raise ValueError("Source assets or adapter changed during staging")
                            # This is the adapter's assessment, not independent verification by the queue.
                            state.update(status=response["status"], stage_report={"path": str(report), "sha256": assets.digest(report)}, assessment="reported by configured local adapter")
                    assets.write_json(dst, state)
            except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as e:
                # Do not overwrite another worker's state on lock contention.
                if "already locked" in str(e):
                    continue
                attempted += 1 if not dst.exists() else 0
                assets.write_json(dst, {"id": id, "status": "blocked", "reason": str(e), "updated": time.time()})
    return status(job)


def status(job):
    job = Path(job).resolve(strict=True)
    manifest = assets.read_json(job / "queue.json")
    states = []
    for id in manifest["ids"]:
        p = state_path(job, id)
        states.append(assets.read_json(p) if p.is_file() else {"id": id, "status": "pending"})
    return {"job": str(job), "states": states, "live_install": "not performed", "publication": "not performed"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sp = p.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("prepare")
    a.add_argument("url")
    a.add_argument("--ids", nargs="+")
    a.add_argument("--expected-count", type=int)
    a = sp.add_parser("run")
    a.add_argument("job")
    a.add_argument("--compute", action="store_true")
    a.add_argument("--adapter", help="Explicit trusted local executable; see docs")
    a.add_argument("--limit", type=int)
    a = sp.add_parser("status")
    a.add_argument("job")
    args = p.parse_args()
    try:
        if args.cmd == "prepare":
            result = {"job": str(prepare(assets.server.resolve(args.url), args.ids, args.expected_count))}
        elif args.cmd == "run":
            result = run(args.job, args.compute, args.adapter, args.limit)
        else:
            result = status(args.job)
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as e:
        print(json.dumps({"status": "blocked", "reason": str(e)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
