"""Local perceptual audio evaluation; no audio is sent to an external service."""
import argparse, array, hashlib, json, math, os, re, statistics, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CHECKPOINT=ROOT/'models'/'audiobox-checkpoint.pt'
AXES=('CE','CU','PC','PQ')
METHOD='Meta Audiobox Aesthetics (CC BY 4.0), full recording in 10-second windows, duration-weighted aggregation. CE = predicted enjoyment; PQ = predicted production quality. These are learned estimates, not direct measures of hooks, vocal identity, or emotion.'
def write_json(path,obj):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
    tmp.replace(path)
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def source_file(folder,t):
    suffix=' ['+t['id'][:8]+'].wav'
    paths=[p for p in folder.glob('*.wav') if p.name.endswith(suffix)]
    if len(paths)!=1:raise ValueError('Missing or ambiguous WAV for '+t['id'])
    return paths[0]
def score_audio(path,predictor,torch):
    # FFmpeg supplies float32 mono; avoid torchaudio codec dependency and full-song GPU batches.
    r=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-vn','-ac','1','-ar','16000','-f','f32le','pipe:1'],capture_output=True,check=True,timeout=120)
    a=array.array('f');a.frombytes(r.stdout)
    if sys.byteorder!='little':a.byteswap()
    if not a:raise ValueError('No audio decoded')
    tensor=torch.frombuffer(a,dtype=torch.float32)
    windows=[tensor[i:i+160000].unsqueeze(0) for i in range(0,len(tensor),160000)]
    scores=[]
    for i in range(0,len(windows),2):
        chunk=windows[i:i+2]
        pred=predictor.forward([{'path':x,'sample_rate':16000} for x in chunk])
        if len(pred)!=len(chunk):raise ValueError('Model result count mismatch')
        for j,(x,p) in enumerate(zip(chunk,pred)):
            if not all(k in p and math.isfinite(float(p[k])) for k in AXES):raise ValueError('Invalid model result')
            scores.append({'start_sec':(i+j)*10,'duration_sec':x.shape[-1]/16000,**{k:float(p[k]) for k in AXES}})
    total=sum(x['duration_sec'] for x in scores)
    return {'axes':{k:round(sum(x[k]*x['duration_sec'] for x in scores)/total,4) for k in AXES},'windows':scores,'duration_sec':total}
def evaluate(folder,limit=None,cpu=False):
    manifest=json.loads((folder/'cc_export_manifest.json').read_text())
    tech=json.loads((folder/'best_version_picker.json').read_text())
    tracks=manifest['tracks']
    if {t['id'] for t in tracks}!={t['id'] for g in tech['groups'] for t in g['takes']}:raise ValueError('Technical report does not match current collection; rerun Best Version Picker')
    if not CHECKPOINT.is_file() or CHECKPOINT.stat().st_size!=415520834:raise RuntimeError('Audiobox checkpoint not ready. Finish Setup Deep Analysis.command.')
    import torch
    torch.set_num_threads(2)
    if cpu:torch.backends.mps.is_available=lambda:False
    from audiobox_aesthetics.infer import initialize_predictor
    ck=digest(CHECKPOINT)
    cachefile=folder/'deep_audio_cache.json'
    try:cache=json.loads(cachefile.read_text())
    except Exception:cache={}
    if cache.get('checkpoint_sha256')!=ck or cache.get('method')!=METHOD:cache={'checkpoint_sha256':ck,'method':METHOD,'tracks':{}}
    predictor=None
    for i,t in enumerate(tracks[:limit] if limit else tracks,1):
        try:
            wav=source_file(folder,t); sha=digest(wav)
            old=cache['tracks'].get(t['id'],{})
            if old.get('sha256')==sha and 'axes' in old:
                print(f'{i}/{len(tracks)} cached {t["title"]}',flush=True);continue
            if predictor is None:predictor=initialize_predictor(str(CHECKPOINT))
            try:out=score_audio(wav,predictor,torch)
            except RuntimeError:
                if str(predictor.device)!='mps':raise
                print('MPS inference failed; retrying on CPU',flush=True)
                del predictor
                torch.mps.empty_cache()
                torch.backends.mps.is_available=lambda:False
                predictor=initialize_predictor(str(CHECKPOINT))
                out=score_audio(wav,predictor,torch)
            cache['tracks'][t['id']]={'sha256':sha,'title':t['title'],**out}
            write_json(cachefile,cache)
            print(f'{i}/{len(tracks)} {t["title"]}: {out["axes"]}',flush=True)
        except Exception as e:
            print(f'ERROR {t["title"]}: {e}',file=sys.stderr,flush=True)
            cache['tracks'][t['id']]={'error':str(e)[:500]}
            write_json(cachefile,cache)
            if predictor is None:raise
    result=rank(folder,manifest,tech,cache)
    return result
def rank(folder,manifest,tech,cache):
    groups=[]
    for g in tech['groups']:
        rows=[]
        for t in g['takes']:
            row={**t}
            a=cache['tracks'].get(t['id'],{})
            # Revalidate against exact audio content before using cached evidence.
            try:valid='axes' in a and a['sha256']==digest(source_file(folder,t))
            except Exception:valid=False
            if valid and 'album_score' in t:
                row['audiobox']=a['axes']
                # Proposed weighting, not a calibrated prediction of release success.
                row['deep_album_score']=round(.35*t['album_score']+4*a['axes']['CE']+2.5*a['axes']['PQ'],2)
            rows.append(row)
        all_ready=all('deep_album_score' in t for t in rows)
        ranked=sorted(rows,key=lambda t:-t.get('deep_album_score',-1))
        w=ranked[0] if all_ready else None
        reasons=[]
        if w:
            reasons.append(f"Predicted enjoyment {w['audiobox']['CE']:.2f}/10; production quality {w['audiobox']['PQ']:.2f}/10; technical score {w['album_score']:.1f}/100.")
            if len(ranked)>1:
                a=ranked[1];margin=w['deep_album_score']-a['deep_album_score']
                reasons.append(f"Compared with {a['title']}: enjoyment {w['audiobox']['CE']:.2f} vs {a['audiobox']['CE']:.2f}; production quality {w['audiobox']['PQ']:.2f} vs {a['audiobox']['PQ']:.2f}; combined margin {margin:.2f}.")
                if margin<3:reasons.append('Close call; listen to both before choosing.')
            else:reasons.append('Only one take in this group.')
        else:reasons.append('Perceptual analysis incomplete for this group; technical selection remains provisional.')
        groups.append({'song':g['song'],'album_winner':w['id'] if w else None,'stamina_winner':g['stamina_winner'],'album_reason':reasons,'takes':ranked})
    result={'title':manifest['title'],'track_count':len(manifest['tracks']),'song_count':len(groups),'complete':all(g['album_winner'] for g in groups),'method':METHOD+' Album blend: 40% enjoyment, 25% production quality, 35% existing technical score. Stamina ranking unchanged.','groups':groups}
    write_json(folder/'deep_version_picker.json',result)
    md=['# '+result['title']+' — Deep Version Picker','',result['method'],'','Complete: '+str(result['complete']),'']
    for g in groups:
        w=next((t for t in g['takes'] if t['id']==g['album_winner']),None)
        md.append('## '+g['song'])
        md.append('Selection: '+(w['title']+' — '+str(w['deep_album_score']) if w else 'Pending'))
        md.extend('- '+s for s in g['album_reason'])
        for t in g['takes']:
            if 'audiobox' in t:md.append(f"- {t['title']}: {t['deep_album_score']:.2f} combined, CE {t['audiobox']['CE']:.2f}, PQ {t['audiobox']['PQ']:.2f}.")
        md.append('')
    (folder/'deep_version_picker.md').write_text('\n'.join(md),encoding='utf-8')
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('--limit',type=int);p.add_argument('--cpu',action='store_true')
    a=p.parse_args();r=evaluate(a.folder.resolve(),a.limit,a.cpu);print('COMPLETE:',r['complete'],flush=True)

