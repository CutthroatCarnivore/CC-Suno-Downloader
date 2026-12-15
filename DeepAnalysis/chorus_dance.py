"""Chorus-specific audio evidence and stamina danceability; no subjective ratings fabricated."""
import json, re, difflib, subprocess, sys, statistics, math
from pathlib import Path
import numpy as np
FF='ffmpeg'
def norm(s):return ' '.join(re.findall(r"[\w]+",s.lower().replace('’',"'")))
def chorus_text(s):
    parts=re.split(r'(?m)^\s*\[([^\]\n]+)\]\s*$',s)
    out=[]
    for i in range(1,len(parts)-1,2):
        if re.search(r'\b(?:chorus|hook|refrain)\b',parts[i],re.I) and not re.search(r'\b(?:pre|post)[ -]chorus',parts[i],re.I):
            lines=[norm(x) for x in parts[i+1].splitlines() if norm(x)]
            if len(lines)>=2 and lines not in out:out.append(lines)
    return out
def read_lrc(p):
    out=[]
    for x in p.read_text(encoding='utf-8-sig').splitlines():
        m=re.match(r'^\[(\d+):(\d+(?:\.\d+)?)\](.*)$',x)
        if m and norm(m[3]):out.append((int(m[1])*60+float(m[2]),norm(m[3])))
    return out
def locate(expected,lrc,dur):
    matches=[]
    for seq in expected:
        n=len(seq)
        for i in range(len(lrc)-n+1):
            block=lrc[i:i+n]
            quality=statistics.mean(difflib.SequenceMatcher(None,a,b[1]).ratio() for a,b in zip(seq,block))
            if quality<.76:continue
            start=block[0][0]
            step=statistics.median([b[0]-a[0] for a,b in zip(block,block[1:])])
            end=min(dur,block[-1][0]+max(.7,min(5,step)),lrc[i+n][0] if i+n<len(lrc) else dur)
            if 4<=end-start<=65:matches.append((start,end,quality))
    selected=[]
    for r in sorted(matches,key=lambda x:(-x[2],x[0])):
        if not any(min(r[1],x[1])-max(r[0],x[0])>1 for x in selected):selected.append(r)
    return sorted(selected)
def decode(p,start,duration):
    r=subprocess.run([FF,'-nostdin','-v','error','-threads','1','-ss',str(max(0,start)),'-i',str(p),'-t',str(duration),'-ac','1','-ar','16000','-f','f32le','pipe:1'],capture_output=True,check=True,timeout=35)
    return np.frombuffer(r.stdout,dtype='<f4')
def clip(x):return float(np.clip(x,0,100))
def rmsdb(x):return 20*np.log10(max(1e-8,float(np.sqrt(np.mean(x*x))))) if x.size else -100.
def audio_features(x,bpm):
    size=2048;hop=320
    if len(x)<size:raise ValueError('Short chorus')
    frames=np.lib.stride_tricks.sliding_window_view(x,size)[::hop]
    spec=np.abs(np.fft.rfft(frames*np.hanning(size),axis=1))
    freq=np.fft.rfftfreq(size,1/16000)
    power=spec**2
    # Mix-level chroma and rhythmic recurrence, not isolated lead melody.
    bins=np.where((freq>=90)&(freq<=4000))[0]
    pc=np.rint(69+12*np.log2(freq[bins]/440)).astype(int)%12
    chroma=np.stack([power[:,bins[pc==i]].sum(axis=1) for i in range(12)],axis=1)
    chroma=np.sqrt(chroma);chroma/=np.maximum(1e-10,np.linalg.norm(chroma,axis=1,keepdims=True))
    seq=np.stack([np.interp(np.linspace(0,1,64),np.linspace(0,1,len(chroma)),chroma[:,i]) for i in range(12)],axis=1)
    seq/=np.maximum(1e-10,np.linalg.norm(seq,axis=1,keepdims=True))
    band=power[:,(freq>=35)&(freq<=180)].sum(axis=1)
    onset=np.maximum(0,np.diff(np.log1p(band)))
    def corr(l):
        if l<1 or len(onset)<l+4:return 0
        a=onset[:-l]-np.mean(onset[:-l]);b=onset[l:]-np.mean(onset[l:]);return float(np.dot(a,b)/max(1e-10,np.linalg.norm(a)*np.linalg.norm(b)))
    lag=round(3000/bpm) if bpm and bpm>0 else 18
    pulse=max(0,max(corr(l) for l in range(max(1,lag-2),lag+3)))
    return seq,pulse,rmsdb(x)
def main(folder,limit=None):
    archive=folder/'Analysis Archive/Original takes'
    base=archive if (archive/'best_version_picker.json').exists() else folder
    tech=json.loads((base/'best_version_picker.json').read_text())
    refs=json.loads((base/'written_lyric_references.json').read_text())
    allrows=[t for g in tech['groups'] for t in g['takes']]
    results=[]
    for i,t in enumerate(allrows[:limit] if limit else allrows,1):
        row={'id':t['id'],'title':t['title'],'group':t['group']}
        try:
            wav=next(folder.glob('* ['+t['id'][:8]+'].wav'),None) # glob brackets are patterns; exact suffix below
            wav=next(p for p in folder.glob('*.wav') if p.name.endswith(' ['+t['id'][:8]+'].wav'))
            lrc=read_lrc(wav.with_suffix('.lrc'))
            sections=locate(chorus_text(refs[t['id']]),lrc,t['duration'])
            row['choruses']=[{'start':round(a,2),'end':round(b,2),'lyric_alignment':round(q,3)} for a,b,q in sections]
            if not sections:raise ValueError('No confidently aligned written chorus')
            seqs=[];pulses=[];lifts=[]
            for a,b,q in sections:
                x=decode(wav,a,b-a);seq,pulse,db=audio_features(x,t.get('bpm'));seqs.append(seq);pulses.append(pulse)
                pre=decode(wav,max(0,a-10),min(10,a))
                if len(pre):lifts.append(db-rmsdb(pre))
            recurrence=[float(np.mean(np.sum(a*b,axis=1))) for j,a in enumerate(seqs) for b in seqs[j+1:]]
            repeat=statistics.mean(recurrence) if recurrence else None
            lift=statistics.mean(lifts) if lifts else None
            cp=statistics.mean(pulses)
            # Conservative heuristic: documented inputs, not trained listener probabilities.
            steady=t['steady_pct']; continuity=100-t['low_band_quiet_pct'];fullpulse=clip(t['pulse_corr']*150)
            dance=clip(.4*steady+.25*fullpulse+.2*continuity+.15*clip(cp*150))
            row.update({'chorus_mix_recurrence':round(repeat,4) if repeat is not None else None,'chorus_lift_db':round(lift,2) if lift is not None else None,'chorus_pulse_corr':round(cp,4),'danceability_heuristic':round(dance,2),'steady_pct':steady,'full_pulse_corr':t['pulse_corr'],'quiet_pct':t['low_band_quiet_pct'],'bpm':t['bpm'],'catchiness_status':'Unvalidated: recurrence and energy are hook proxies only','vocal_delivery_status':'Not measured: requires isolated vocals and listening or suitable model'})
        except Exception as e:row['error']=str(e)[:250]
        results.append(row);print(f"{i}/{len(allrows)} {row['title']} choruses={len(row.get('choruses',[]))} dance={row.get('danceability_heuristic')} recurrence={row.get('chorus_mix_recurrence')} error={row.get('error','')}",flush=True)
    groups=[]
    for g in tech['groups']:
        rows=[r for r in results if r['group']==g['song']]
        valid=[r for r in rows if 'danceability_heuristic' in r]
        winner=max(valid,key=lambda r:r['danceability_heuristic']) if len(valid)==len(g['takes']) else None
        groups.append({'song':g['song'],'dance_winner':winner['id'] if winner else None,'dance_winner_title':winner['title'] if winner else None,'takes':rows})
    result={'title':tech['title'],'track_count':len(results),'complete':len(results)==len(allrows) and all('error' not in r for r in results),'method':'Choruses aligned from written section labels to LRC. Compare time-normalized mix chroma across repetitions, chorus-vs-preceding RMS, chorus beat-lag autocorrelation. Danceability heuristic: 40% steady-pulse windows, 25% full-track pulse correlation (scaled), 20% low-band continuity, 15% chorus pulse correlation (scaled). Not a calibrated danceability probability. No vocal or subjective catchiness score is inferred.','groups':groups,'tracks':results}
    out=folder/('chorus_dance_smoke.json' if limit else 'chorus_dance_report.json');out.write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print('Saved',out,'complete',result['complete'],flush=True)
    return result
if __name__=='__main__':main(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else None)

