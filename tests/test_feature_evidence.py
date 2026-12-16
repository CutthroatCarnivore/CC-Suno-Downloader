import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from feature_evidence import attach
p={"style":"fixture","settings":{"voice":"owner"},"exclude":"none","audio_measurements":{"source_sha256":"abc"},"evidence":[]}
r={"source_sha256":"abc","features":{"bpm":120}}
q=attach(p,r)
assert q["style"]==p["style"] and q["settings"]==p["settings"] and q["exclude"]==p["exclude"]
assert q["detailed_audio_features"]==r and "detailed_audio_features" not in p
assert attach(q,r)==q
try:attach(p,{"source_sha256":"wrong"});raise AssertionError("mismatch accepted")
except ValueError:pass
print("Exact source evidence attachment tests passed.")
