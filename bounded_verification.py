"""Run at most two explicit local verification jobs, with a shared deadline.
Commands must come from trusted caller code. No shell, downloads or installation.
"""
import os,signal,subprocess,time,uuid
def run(tasks,workers=2,seconds=60):
    if workers not in (1,2) or not 1<=seconds<=120 or not 1<=len(tasks)<=2:raise ValueError("Bounded local verification only")
    ids=[t["id"] for t in tasks];packs=[t["pack"] for t in tasks]
    if len(set(ids))!=len(ids) or len(set(packs))!=len(packs):raise ValueError("Require distinct recordings and packs")
    for i in ids:
        if str(uuid.UUID(i))!=i:raise ValueError("Canonical recording ID required")
    env={**os.environ,"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1"}
    started=time.monotonic();active=[];results=[]
    try:
        for i in range(0,len(tasks),workers):
            for t in tasks[i:i+workers]:
                p=subprocess.Popen(t["argv"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env,start_new_session=True)
                active.append((t,p))
            for t,p in active:
                out,err=p.communicate(timeout=max(.01,seconds-(time.monotonic()-started)))
                results.append({"id":t["id"],"exit":p.returncode,"stdout":out,"stderr":err})
            active.clear()
        return {"seconds":time.monotonic()-started,"results":results}
    finally:
        for _,p in active:
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
        for _,p in active:
            try:p.communicate(timeout=3)
            except subprocess.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                p.communicate()
