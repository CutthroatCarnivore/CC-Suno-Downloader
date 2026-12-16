import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from media_prep import lrc_to_srt,parse_lrc
s=lrc_to_srt("[00:01.00]One\n[00:03.25]Two",10)
assert "00:00:01,000 --> 00:00:03,250" in s
assert "00:00:03,250 --> 00:00:10,000" in s
assert len(parse_lrc("[00:01.00][00:03.00]Same",5))==2
try:parse_lrc("[00:06.00]Late",5);raise AssertionError("bad cue accepted")
except ValueError:pass
print("Media preparation tests passed.")
