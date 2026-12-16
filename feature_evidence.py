"""Attach local detailed analysis to an exact existing preset without modifying style/settings."""
from copy import deepcopy

def attach(preset,receipt,full_beat=None):
    original=preset.get("audio_measurements") or {}
    h=original.get("source_sha256")
    if not h or receipt.get("source_sha256")!=h:raise ValueError("Detailed receipt does not match prior audio hash")
    if full_beat is not None and full_beat.get("source_sha256")!=h:raise ValueError("Full beat receipt mismatch")
    p=deepcopy(preset);p["detailed_audio_features"]=receipt
    if full_beat is not None:p["independent_beat_estimate"]=full_beat
    evidence={"method":"audio_measurement","source":"Pinned MIT Music Analyzer/librosa local center excerpt; signal estimates only"}
    if evidence not in p["evidence"]:p["evidence"].append(evidence)
    return p
