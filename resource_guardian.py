"""Point-in-time process-presence review; never kills or pauses processes."""
import argparse,json,subprocess
from pathlib import PurePath
PROTECTED={"obs","obs64","itgmania","ccmania++","stepmania","outfox"}
def classify(lines,owner_idle=False):
    matches=sorted({PurePath(s.strip()).name.casefold() for s in lines if PurePath(s.strip()).name.casefold() in PROTECTED})
    return {"status":"owner_confirmed_idle" if owner_idle else "protected_process_present" if matches else "none_detected","protected_processes":matches,"heavy_work_review_permitted":owner_idle or not matches,"scope":"process presence is not active streaming; owner idle confirmation is session-specific, not proof of capacity"}
def detect(owner_idle=False):
    try:
        p=subprocess.run(["ps","-axo","comm="],capture_output=True,text=True,check=True,timeout=3)
        if not p.stdout.strip():raise ValueError("empty listing")
        return classify(p.stdout.splitlines(),owner_idle)
    except (OSError,ValueError,subprocess.SubprocessError):return {"status":"unknown","protected_processes":[],"heavy_work_review_permitted":False,"scope":"process check failed"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--owner-confirmed-idle",action="store_true");a=p.parse_args()
    print(json.dumps(detect(a.owner_confirmed_idle),indent=2))
