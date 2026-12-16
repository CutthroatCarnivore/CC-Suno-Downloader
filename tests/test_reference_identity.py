import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from reference_identity import identify
r=identify("https://open.spotify.com/track/0123456789012345678901?si=abc")
assert r["url"]=="https://open.spotify.com/track/0123456789012345678901" and not r["ai_ingestion_allowed"]
r=identify("https://www.youtube.com/watch?v=abcdefghijk&list=PL12345678")
assert r["kind"]=="playlist" and r["audio_access"]=="not performed"
print("Streaming reference identity and separation tests passed.")
