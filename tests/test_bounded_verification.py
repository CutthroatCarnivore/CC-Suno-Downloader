import sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bounded_verification import run
a={"id":"00000000-0000-0000-0000-000000000001","pack":"a","argv":[sys.executable,"-c","print('a')"]}
b={"id":"00000000-0000-0000-0000-000000000002","pack":"b","argv":[sys.executable,"-c","print('b')"]}
assert [r["stdout"].strip() for r in run([a,b])["results"]]==["a","b"]
try:run([a,{**b,"pack":"a"}]);raise AssertionError("overlap accepted")
except ValueError:pass
try:run([{**a,"argv":[sys.executable,"-c","import time;time.sleep(10)"]}],seconds=1);raise AssertionError("deadline ignored")
except subprocess.TimeoutExpired:pass
print("Bounded verification concurrency, distinct scope and deadline tests passed.")
