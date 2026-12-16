"""Deterministic, local version comparison. No models, uploads or generated lyrics."""
import array, collections, concurrent.futures, difflib, json, math, re, statistics, subprocess, sys, unicodedata
from pathlib import Path

def clamp(x,lo=0,hi=100):return max(lo,min(hi,x))
def version_group(name):
    name=unicodedata.normalize('NFC',name).strip()
    m=re.search(r'\s*[\(\[]\s*(?:version|take|v)\s*[- ]?(\d+)\s*[\)\]]\s*$',name,re.I)
    if not m:m=re.search(r'\s+(?:version|take|v)\s*[- ]?(\d+)\s*$',name,re.I)
    return (name[:m.start()].strip(),int(m[1])) if m else (name,None)
def words(s):
    s=unicodedata.normalize('NFKC',s).lower().replace('’',"'")
    return re.findall(r"\b[\w]+(?:'[\w]+)?\b",s)
def lrc_info(p):
    if not p.is_file():return None
    lines=[]
    for line in p.read_text(encoding='utf-8-sig').splitlines():
        m=re.match(r'^\[(\d+):(\d+(?:\.\d+)?)\](.*)$',line)
        if m:
            text=re.sub(r'<\d+:\d+(?:\.\d+)?>','',m[3]).strip()
            if text:lines.append((60*int(m[1])+float(m[2]),text))
    if len(lines)<2:return None
    return {'tokens':words(' '.join(x[1] for x in lines)), 'lines':len(lines),'first':lines[0][0],'last':lines[-1][0]}
def intended_lyrics(folder,group):
    # Optional user-supplied references: {"base song title": "written lyrics"}.
    p=folder/'written_group_lyrics.json'
    if not p.is_file():return None
    x=json.loads(p.read_text()).get(group)
    return words(re.sub(r'\[[^\]]*\]','',x)) if isinstance(x,str) else None
def ac(x,lag):
    a=x[:-lag];b=x[lag:]
    aa=sum(v*v for v in a);bb=sum(v*v for v in b)
    return sum(u*v for u,v in zip(a,b))/math.sqrt(aa*bb) if aa and bb else 0.0
def best_period(x,target=None):
    if len(x)<250:return (None,0)
    # 100 Hz onset envelope. Broad range, with a weak prior only to resolve half/double time.
    lo,hi=27,67
    v={l:ac(x,l) for l in range(lo-1,hi+2)}
    def merit(l):
        bpm=6000/l
        prior=0.035*abs(math.log2(bpm/target)) if target else 0
        return v[l]-prior
    k=max(range(lo,hi+1),key=merit)
    a,b,c=v[k-1],v[k],v[k+1]
    den=a-2*b+c
    shift=clamp(.5*(a-c)/den,-.5,.5) if den<0 else 0
    return 6000/(k+shift),b
def percentile(v,p):
    v=sorted(v);return v[min(len(v)-1,max(0,round((len(v)-1)*p)))] if v else 0
def audio_metrics(path,target):
    cmd=['ffmpeg','-nostdin','-hide_banner','-nostats','-loglevel','info','-threads','1','-i',str(path),'-vn','-af','ebur128=peak=true:framelog=verbose,lowpass=f=160,aresample=2000,aformat=sample_fmts=s16:channel_layouts=mono','-f','s16le','pipe:1']
    r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=True)
    samples=array.array('h');samples.frombytes(r.stdout)
    if sys.byteorder!='little':samples.byteswap()
    env=[math.sqrt(sum(v*v for v in samples[i:i+20])/20) for i in range(0,len(samples)-19,20)]
    if len(env)<500:raise ValueError('Audio too short for rhythm analysis')
    # Compression reduces kick-amplitude bias; a 30 ms lag captures low-band attacks.
    log=[math.log1p(x/120) for x in env]
    on=[max(0,log[i]-log[max(0,i-3)]) for i in range(len(log))]
    core=on[100:-100]
    bpm,corr=best_period(core,target)
    chunks=[]
    for i in range(100,len(on)-1200,1200):
        seg=on[i:i+1200]
        b,c=best_period(seg,bpm or target)
        chunks.append((b,c))
    credible=[b for b,c in chunks if b and c>=.12]
    drift=statistics.median(abs(x-bpm) for x in credible) if credible and bpm else None
    coverage=sum(c>=.12 and b is not None and bpm is not None and abs(b-bpm)<=3 for b,c in chunks)/max(1,len(chunks))
    # Low-band quiet windows are an instrumental-break proxy, not a proven missing kick.
    active=percentile(env,.75)
    windows=[statistics.mean(env[i:i+100]) for i in range(0,len(env)-99,100)]
    quiet=sum(v<active*.13 for v in windows[1:-1])/max(1,len(windows)-2)
    logtxt=r.stderr.decode('utf-8','replace').rsplit('Summary:',1)[-1]
    def get(pattern):
        m=re.search(pattern,logtxt);return float(m[1]) if m else None
    loud=get(r'I:\s*(-?\d+(?:\.\d+)?)\s+LUFS')
    lra=get(r'LRA:\s*(-?\d+(?:\.\d+)?)\s+LU')
    peak=get(r'Peak:\s*(-?\d+(?:\.\d+)?)\s+dBFS')
    # No arbitrary bonus for loudness; only flag extremes and insufficient headroom.
    mix=100
    if peak is not None:mix-=max(0,peak+1)*12+max(0,peak)*24
    if loud is not None:mix-=max(0,-19-loud)*2+max(0,loud+8)*3
    if lra is not None:mix-=max(0,1.5-lra)*5+max(0,lra-13)*2
    pulse=clamp(45+100*corr)
    stable=clamp(100*coverage*.75+25*(1-min(1,(drift if drift is not None else 8)/8)))
    continuous=clamp(100-quiet*130)
    targetscore=clamp(100-abs(bpm-target)*3) if bpm and target else None
    rhythm=(pulse*.35+stable*.40+continuous*.25)
    if targetscore is not None:rhythm=.85*rhythm+.15*targetscore
    return dict(duration=round(len(env)/100,2),bpm=round(bpm,2) if bpm else None,pulse_corr=round(corr,3),steady_pct=round(coverage*100,1),tempo_dev=round(drift,2) if drift is not None else None,low_band_quiet_pct=round(quiet*100,1),lufs=loud,lra=lra,true_peak=peak,mix_score=round(clamp(mix),2),rhythm_score=round(rhythm,2))
def target_from(t):
    x=t.get('target_bpm')
    return float(x) if isinstance(x,(float,int)) and 60<=x<=230 else None
def measure(server,folder,t):
    stem=server.safe(t['title'])+' ['+t['id'][:8]+']'
    wav=folder/(stem+'.wav'); lrc=folder/(stem+'.lrc')
    base,version=version_group(t['title'])
    row={'id':t['id'],'title':t['title'],'group':base,'version':version,'target_bpm':target_from(t),'song_url':'https://suno.com/song/'+t['id']}
    if not wav.is_file():return {**row,'error':'WAV missing'}
    try:row.update(audio_metrics(wav,row['target_bpm']))
    except Exception as e:return {**row,'error':str(e)[:300]}
    try:row['_lyrics']=lrc_info(lrc) if server.valid_lrc(lrc) else None
    except Exception:row['_lyrics']=None
    return row
def compare_lyrics(a,b):
    return difflib.SequenceMatcher(None,a,b,autojunk=False).ratio()
def capture_written_references(server,data,folder):
    p=folder/'written_lyric_references.json'
    try: cache=json.loads(p.read_text(encoding='utf-8'))
    except Exception:cache={}
    ids=[t['id'] for t in data['tracks'] if t['id'] not in cache]
    try:
        visible=set(json.loads(server.browser('JSON.stringify([...document.querySelectorAll("tr[data-id]")].map(r=>r.dataset.id))')))
        ids=[x for x in ids if x in visible]
        for i in range(0,len(ids),4):
            wanted=json.dumps(ids[i:i+4])
            js='''(()=>{let out={};for(let id of '''+wanted+'''){let row=[...document.querySelectorAll("tr[data-id]")].find(r=>r.dataset.id===id);if(!row)continue;row.querySelector("button.lib-title-btn")?.click();let d=document.querySelector('button[title="Copy lyrics"]')?.closest("details");let txt=d?.querySelector("pre")?.innerText;if(txt&&d.parentElement.innerText.includes(id))out[id]=txt}return JSON.stringify(out)})()'''
            cache.update(json.loads(server.browser(js)))
    except Exception:pass
    if cache:p.write_text(json.dumps(cache,ensure_ascii=False,indent=2),encoding='utf-8')
    return {k:words(re.sub(r'\[[^\]]*\]','',v)) for k,v in cache.items() if isinstance(v,str)}


def run(server,data):
    folder=server.folder(data)
    tracks=data['tracks']
    references=capture_written_references(server,data,folder)
    # Two workers max, one ffmpeg decoding thread apiece. No network calls for audio analysis.
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(lambda t:measure(server,folder,t),tracks))
    import version_identity
    base=getattr(server,'BASE',None)
    catalog=Path(base)/'Catalog'/'Tracks' if base else None
    groups,identity_audit=version_identity.partition(rows,tracks,references,folder,catalog)
    (folder/'version_identity_report.json').write_text(json.dumps({'method':version_identity.METHOD,'groups':identity_audit},indent=2,ensure_ascii=False))
    ranked=[]
    for g in groups:
        measured=[r for r in g if 'error' not in r]
        fallback=intended_lyrics(folder,g[0]['group'])
        for r in measured:
            expected=references.get(r['id']) or fallback
            lyr=r.pop('_lyrics',None)
            r['_tokens']=lyr['tokens'] if lyr else None
            r['lrc_lines']=lyr['lines'] if lyr else None
            r['last_lyric_sec']=lyr['last'] if lyr else None
            r['lyrics_reference_source']='Toolkit written lyrics' if r['id'] in references else 'local draft' if fallback else None
            r['lyrics_reference_match_pct']=round(compare_lyrics(expected,lyr['tokens'])*100,1) if expected and lyr else None
        for r in measured:
            tok=r.get('_tokens')
            peers=[a['_tokens'] for a in measured if a is not r and a.get('_tokens')]
            r['peer_lyrics_agreement_pct']=round(statistics.mean(compare_lyrics(tok,b) for b in peers)*100,1) if tok and peers else None
            # A reference match is only a text-alignment proxy, not vocal or pronunciation analysis.
            q=r['lyrics_reference_match_pct']
            if q is not None:
                album=.40*r['mix_score']+.35*r['rhythm_score']+.25*q
                stamina=.15*r['mix_score']+.75*r['rhythm_score']+.10*q
            else:
                album=(.40*r['mix_score']+.35*r['rhythm_score'])/.75
                stamina=(.15*r['mix_score']+.75*r['rhythm_score'])/.90
            r['album_score']=round(album,2);r['stamina_score']=round(stamina,2)
            r['needs_listening']=True
        # Don't compare unlike score rubrics if some versions lack a reference match.
        if any(r['lyrics_reference_match_pct'] is None for r in measured):
            for r in measured:
                r['album_score']=round((.40*r['mix_score']+.35*r['rhythm_score'])/.75,2)
                r['stamina_score']=round((.15*r['mix_score']+.75*r['rhythm_score'])/.90,2)
        for r in measured:r.pop('_tokens',None)
        album=sorted(measured,key=lambda r:(-r['album_score'],-r['rhythm_score'],r['title'],r['id']))
        stamina=sorted(measured,key=lambda r:(-r['stamina_score'],-r['rhythm_score'],r['title'],r['id']))
        def explanation(order,metric):
            if not order:return ['No verified audio available.']
            w=order[0]
            reasons=[f"{w['bpm']:.1f} BPM estimated; {w['steady_pct']:.0f}% of 12-second windows show a consistent pulse.",f"Integrated loudness {w['lufs']} LUFS, true peak {w['true_peak']} dBFS, loudness range {w['lra']} LU."]
            if w['target_bpm']:reasons.append(f"Requested tempo {w['target_bpm']:.0f} BPM; measured difference {abs(w['bpm']-w['target_bpm']):.1f} BPM.")
            if w['lyrics_reference_match_pct'] is not None:reasons.append(f"{w['lyrics_reference_match_pct']:.0f}% text-sequence match to {w['lyrics_reference_source']}; this is a lyrics-alignment proxy.")
            if w['lrc_lines'] is None:reasons.append('Timed lyrics unavailable; delivery not checked.')
            if len(order)>1:
                alt=order[1];delta=w[metric]-alt[metric]
                reasons.append(f"Versus {alt['title']}: +{delta:.1f} points; steady pulse {w['steady_pct']:.0f}% vs {alt['steady_pct']:.0f}%; true peak {w['true_peak']} vs {alt['true_peak']} dBFS.")
                if delta<3:reasons.append('Close decision: prioritize a listening comparison before release.')
            else:reasons.append('Only one audio take available in this group.')
            if len(order)<len(g):reasons.append('At least one competing take could not be analyzed.')
            return reasons
        ranked.append(dict(song=g[0]['group'],album_winner=album[0]['id'] if album else None,stamina_winner=stamina[0]['id'] if stamina else None,album_reason=explanation(album,'album_score'),stamina_reason=explanation(stamina,'stamina_score'),takes=album+[r for r in g if 'error' in r]))
    result={'title':data['title'],'track_count':len(rows),'song_count':len(groups),'groups':ranked,'identity_method':version_identity.METHOD,'identity_review_required':any(g['review_required'] for g in identity_audit),'method':'Provisional signal-based ranking: mix headroom and loudness, beat periodicity, tempo consistency, low-band continuity, and available written-lyric agreement. No listening, singer identification, melody/hook judgment, or pronunciation analysis; review the recommended tracks before distribution. Missing audio is excluded; missing lyrics are explicitly reported. Scores are not commercial-quality probabilities.'}
    (folder/'best_version_picker.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    md=['# '+data['title']+' — Best Version Picker','',result['method'],'',result['identity_method'],'','## Provisional final album cut','']
    for i,g in enumerate(ranked,1):
        w=next((x for x in g['takes'] if x['id']==g['album_winner']),None)
        sw=next((x for x in g['takes'] if x['id']==g['stamina_winner']),None)
        md.append(f"{i}. **{w['title'] if w else g['song']+' — unavailable'}**"+(f" — {w['album_score']:.1f}/100 ([Suno]({w['song_url']}))" if w else ''))
        for reason in g['album_reason']:md.append('   - '+reason)
        if sw:md.append(f"   - Stamina pick: {sw['title']} ({sw['stamina_score']:.1f}/100).")
        md.append('')
    md.extend(['## All takes',''])
    for g in ranked:
        md.append('### '+g['song'])
        for r in g['takes']:
            md.append(f"- {r['title']}: "+(r['error'] if 'error' in r else f"album {r['album_score']:.1f}, stamina {r['stamina_score']:.1f}, {r['bpm']} BPM, {r['steady_pct']}% steady, {r['lufs']} LUFS, {r['true_peak']} dBFS."))
        md.append('')
    (folder/'best_version_picker.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    return result

