"""Predict chorus enjoyment and production with installed Audiobox model; not a catchiness classifier."""
import json,math,os,sys,hashlib
from pathlib import Path
from chorus_dance import decode
os.environ.setdefault('HF_HUB_OFFLINE','1')
os.environ.setdefault('PYTORCH_ENABLE_MPS_FALLBACK','1')
from analyze import CHECKPOINT, digest, source_file, write_json
METHOD='Meta Audiobox Aesthetics CE (predicted enjoyment) and PQ (predicted production quality), evaluated on every LRC-aligned chorus in 10-second windows, duration-weighted. Enjoyment is not a memorability or emotional delivery score.'
def run(folder,limit=None):
    import torch
    from audiobox_aesthetics.infer import initialize_predictor
    torch.set_num_threads(2)
    r=json.loads((folder/'chorus_dance_report.json').read_text())
    path=folder/'chorus_aesthetics.json'
    sha=digest(CHECKPOINT)
    try:cache=json.loads(path.read_text())
    except Exception:cache={}
    if cache.get('method')!=METHOD or cache.get('checkpoint_sha256')!=sha:cache={'method':METHOD,'checkpoint_sha256':sha,'tracks':{}}
    pred=None
    def analyze(wav,secs):
        results=[]
        for sec in secs:
            a=decode(wav,sec['start'],sec['end']-sec['start']).copy()
            windows=[]
            for i in range(0,len(a),160000):
                b=torch.from_numpy(a[i:i+160000]).unsqueeze(0)
                x=pred.forward([{'path':b,'sample_rate':16000}])[0]
                if not all(math.isfinite(float(x[k])) for k in ('CE','PQ','CU','PC')):raise ValueError('Nonfinite score')
                windows.append({'seconds':b.shape[-1]/16000,**{k:float(x[k]) for k in ('CE','PQ','CU','PC')}})
            if not windows:raise ValueError('Empty chorus')
            results.append({'section':sec,'windows':windows})
        ws=[w for s in results for w in s['windows']];total=sum(w['seconds'] for w in ws)
        return {'sections':results,'axes':{k:round(sum(w[k]*w['seconds'] for w in ws)/total,4) for k in ('CE','PQ','CU','PC')},'provider':str(pred.device)}
    for i,t in enumerate(r['tracks'][:limit] if limit else r['tracks'],1):
        try:
            if not t.get('choruses'):raise ValueError('No aligned chorus')
            wav=source_file(folder,t);hash=digest(wav)
            old=cache['tracks'].get(t['id'],{})
            if old.get('sha256')==hash and 'axes' in old and [s['section'] for s in old['sections']]==t['choruses']:continue
            if pred is None:
                print('Loading Audiobox model',flush=True)
                pred=initialize_predictor(str(CHECKPOINT))
            try:score=analyze(wav,t['choruses'])
            except RuntimeError as e:
                if str(pred.device)!='mps':raise
                print('MPS error; CPU retry',str(e)[:180],flush=True);del pred;torch.mps.empty_cache();torch.backends.mps.is_available=lambda:False
                pred=initialize_predictor(str(CHECKPOINT));score=analyze(wav,t['choruses'])
            cache['tracks'][t['id']]={'title':t['title'],'sha256':hash,**score}
            print(i,t['title'],score['axes'],score['provider'],flush=True)
        except Exception as e:
            cache['tracks'][t['id']]={'title':t['title'],'error':str(e)[:500]}
            print('ERROR',t['title'],str(e)[:500],flush=True)
            write_json(path,cache)
            if pred is None:raise
        write_json(path,cache)
    return cache
if __name__=='__main__':run(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else None)

