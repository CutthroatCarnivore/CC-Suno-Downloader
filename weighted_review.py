"""Evidence-backed weighted album review. Never treat proxy measurements as human musical judgments."""
import json,math,re,secrets,subprocess,urllib.parse,threading
from pathlib import Path
WEIGHTS={'catchiness':25,'vocals':25,'danceability':25,'production':10,'arrangement':10,'lyrics':5}
HUMAN=('catchiness','vocals','arrangement','lyrics')
JOBS={}
LOCK=threading.Lock()
FF='ffmpeg'
def read(p,default):
    try:return json.loads(p.read_text())
    except (OSError,json.JSONDecodeError):return default
def atomic(p,obj):
    tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False));tmp.replace(p)
def prepare(folder,ids=None):
    archive=folder/'Analysis Archive/Original takes'
    base=archive if (archive/'best_version_picker.json').is_file() else folder
    tech=read(base/'best_version_picker.json',{})
    chorus=read(folder/'chorus_dance_report.json',{})
    tr={t['id']:t for g in tech.get('groups',[]) for t in g['takes']}
    cr={t['id']:t for t in chorus.get('tracks',[])}
    if not tr or set(tr)!=set(cr) or (ids is not None and not set(ids).issubset(tr)):raise ValueError('Run matching chorus and technical analysis first.')
    vocals=read(folder/'chorus_vocal_diagnostics.json',{}).get('tracks',{})
    aes=read(folder/'chorus_aesthetics.json',{}).get('tracks',{})
    manual=read(folder/'review_ratings.json',{})
    cur={t['id'] for t in read(folder/'final_album_cut.json',{}).get('tracks',[])}
    groups=[];sources={}
    for g in tech['groups']:
        rows=[]
        for t in g['takes']:
            id=t['id'];c=cr[id]
            paths=[p for p in folder.glob('*.wav') if p.name.endswith(' ['+id[:8]+'].wav')]
            if len(paths)!=1:raise ValueError('Missing or ambiguous WAV '+id)
            sources[id]=paths[0]
            v=vocals.get(id,{})
            a=aes.get(id,{})
            h=manual.get(id,{})
            vals={k:None for k in WEIGHTS}
            vals['danceability']=c.get('danceability_heuristic')
            vals['production']=t.get('mix_score')
            for k in HUMAN:
                value=h.get(k)
                if isinstance(value,(float,int)) and not isinstance(value,bool) and math.isfinite(value) and 0<=value<=100:vals[k]=value
            coverage=sum(w for k,w in WEIGHTS.items() if vals[k] is not None)
            weighted=round(sum(WEIGHTS[k]*v0/100 for k,v0 in vals.items() if v0 is not None),2)
            row={'id':id,'title':t['title'],'current':id in cur,'scores':vals,'coverage':coverage,'weighted_points':weighted,'final_score':weighted if coverage==100 else None,'choruses':c.get('choruses',[]),'recurrence':c.get('chorus_mix_recurrence'),'lift_db':c.get('chorus_lift_db'),'bpm':t.get('bpm'),'steady_pct':t.get('steady_pct'),'technical_mix_score':t.get('mix_score'),'vocal_pitch':v.get('pitch'),'chorus_asr_agreement':v.get('asr_text_agreement'),'chorus_audiobox':a.get('axes'),'vocal_error':v.get('error'),'aesthetics_error':a.get('error')}
            # A distinct auto screen; the approved artistic rubric is not filled with proxies.
            # Clip model estimates only for this heuristic, preserve original model outputs in evidence.
            def scale(x):return max(0,min(100,float(x)))
            axes=row['chorus_audiobox']
            row['auto_screen']=None
            if axes and all(k in axes for k in ('CE','PQ')) and row['recurrence'] is not None and vals['danceability'] is not None and vals['production'] is not None:
                hook=.7*scale(axes['CE']*10)+.3*scale(row['recurrence']*100)
                prod=.6*scale(axes['PQ']*10)+.4*scale(vals['production'])
                row['auto_screen']=round((25*hook+25*vals['danceability']+10*prod)/60,2)
                row['hook_proxy']=round(hook,2)
                row['production_proxy_blend']=round(prod,2)
            rows.append(row)
        screened=all(r['auto_screen'] is not None for r in rows)
        screen=max(rows,key=lambda r:r['auto_screen']) if screened else None
        ready=all(r['final_score'] is not None for r in rows)
        winner=max(rows,key=lambda r:r['final_score']) if ready else None
        groups.append({'song':g['song'],'takes':rows,'final_winner':winner['id'] if winner else None,'auto_screen_winner':screen['id'] if screen else None})
    result={'title':tech['title'],'weights':WEIGHTS,'groups':groups,'track_count':len(tr),'chorus_count':sum(len(x.get('choruses',[])) for x in cr.values()),'vocal_diagnostics_count':sum('pitch'in vocals.get(i,{}) for i in tr),'chorus_aesthetics_count':sum('axes'in aes.get(i,{}) for i in tr),'complete':all(g['final_winner'] for g in groups),'auto_screen_complete':all(g['auto_screen_winner'] for g in groups),'auto_screen_method':'Provisional automated screening only: equal 25-point weights for hook-related proxy (70% predicted enjoyment, 30% mix recurrence) and danceability, plus 10 points for production proxy (60% predicted production quality, 40% technical mix score), normalized over 60 points. Not the approved final 100-point rubric. Vocal, arrangement, and lyric accuracy judgments are excluded; ASR and vocal periodicity remain visible as diagnostics.','method':'Danceability and technical production are automated heuristic scores. Catchiness, vocal delivery, arrangement and lyrical accuracy are independently reviewed on the supplied recordings (0–100). Recurrence, chorus lift, Audiobox enjoyment, pitch and ASR agreement are supporting evidence, not substituted scores. Missing criteria remain unscored. No Suno membership updates are performed by this review.'}
    return result,sources
def report(folder,ids=None):
    result,sources=prepare(folder,ids)
    atomic(folder/'weighted_album_review.json',result)
    md=['# '+result['title']+' — weighted audio review','',result['method'],'',f"Recordings: {result['track_count']}; chorus sections: {result['chorus_count']}; separated vocal diagnostics: {result['vocal_diagnostics_count']}; Audiobox chorus analyses: {result['chorus_aesthetics_count']}.",'','| Take | Danceability | Production proxy | Chorus recurrence | Chorus lift dB | ASR agreement | Coverage | Final weighted score |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for g in result['groups']:
        for t in g['takes']:
            def fmt(v):return '—' if v is None else f'{v:.2f}'
            md.append(f"| [{t['title']}](https://suno.com/song/{t['id']}){' (current album)' if t['current'] else ''} | {fmt(t['scores']['danceability'])} | {fmt(t['scores']['production'])} | {fmt(t['recurrence'])} | {fmt(t['lift_db'])} | {fmt(t['chorus_asr_agreement'])} | {t['coverage']}% | {fmt(t['final_score'])} |")
    md.extend(['','## Automated comparison shortlist','',result['auto_screen_method'],'','| Song | Auto screening pick | Score | Current album | Difference |','|---|---|---:|---|---:|'])
    for g in result['groups']:
        w=next((t for t in g['takes'] if t['id']==g['auto_screen_winner']),None)
        cur=next((t for t in g['takes'] if t['current']),None)
        if w:
            delta='—' if not cur or cur['auto_screen'] is None else f"{w['auto_screen']-cur['auto_screen']:+.2f}"
            md.append(f"| {g['song']} | {w['title']} | {w['auto_screen']:.2f} | {cur['title'] if cur else '—'} | {delta} |")
        else:md.append(f"| {g['song']} | Pending model evidence | — | — | — |")
    md.extend(['','## Selection status',''])
    for g in result['groups']:
        t=next((t for t in g['takes'] if t['id']==g['final_winner']),None)
        md.append('- '+g['song']+': '+(t['title']+f" ({t['final_score']:.2f})" if t else 'Pending complete weighted review'))
    (folder/'weighted_album_review.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    return result,sources
def open_review(folder,ids):
    r,sources=report(folder,ids)
    job=secrets.token_hex(16)
    with LOCK:
        JOBS[job]=(folder,sources,set(ids))
        if len(JOBS)>32:JOBS.pop(next(iter(JOBS)))
    return {**r,'job':job}
def save(job,id,ratings):
    if job not in JOBS:raise ValueError('Review session expired; reload.')
    folder,sources,ids=JOBS[job]
    if id not in sources or not isinstance(ratings,dict) or set(ratings)!=set(HUMAN):raise ValueError('Invalid rating')
    if any(v is not None and (not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) or not 0<=v<=100) for v in ratings.values()):raise ValueError('Ratings must be between 0 and 100')
    with LOCK:
        p=folder/'review_ratings.json';r=read(p,{});r[id]=ratings;atomic(p,r)
        out,_=report(folder,ids)
    return {**out,'job':job}
def http_get(h,s):
    path=urllib.parse.urlsplit(h.path).path
    if not path.startswith('/review'):return False
    if h.headers.get('Host') not in ('127.0.0.1:8768','localhost:8768'):h.send_error(403);return True
    if path in ('/review','/review/'):
        data=HTML.replace('TOKEN_PLACEHOLDER',s.TOKEN).encode()
        h.send_response(200);h.send_header('Content-Type','text/html; charset=utf-8');h.send_header('Content-Length',str(len(data)));h.send_header('Cache-Control','no-store');h.end_headers();h.wfile.write(data);return True
    m=re.fullmatch(r'/review/audio/([a-f0-9]{32})/([a-f0-9-]{36})/([0-9]+|vocals)',path)
    if not m or m[1] not in JOBS:h.send_error(404);return True
    folder,sources,_=JOBS[m[1]]
    id=m[2]
    if id not in sources:h.send_error(404);return True
    try:
        if m[3]=='vocals':
            p=folder/'Chorus Review'/(id+'.wav')
            if not p.is_file():raise ValueError('Vocal clip not ready')
            body=p.read_bytes();typ='audio/wav'
        else:
            r=read(folder/'chorus_dance_report.json',{});t=next(t for t in r['tracks'] if t['id']==id)
            sec=t['choruses'][int(m[3])];a=float(sec['start']);b=float(sec['end'])
            if not 0<=a<b or b-a>65:raise ValueError('Invalid interval')
            body=subprocess.run([FF,'-nostdin','-v','error','-threads','1','-ss',str(a),'-i',str(sources[id]),'-t',str(b-a),'-ac','2','-ar','44100','-codec:a','libmp3lame','-b:a','160k','-f','mp3','pipe:1'],capture_output=True,check=True,timeout=35).stdout;typ='audio/mpeg'
        if not body or len(body)>15_000_000:raise ValueError('Invalid clip')
        # Short clips are served directly; support single byte ranges for HTML audio.
        start,end=0,len(body)-1;status=200;header=h.headers.get('Range')
        if header:
            r=re.fullmatch(r'bytes=(\d+)-(\d*)',header)
            if not r:h.send_error(416);return True
            start=int(r[1]);end=min(end,int(r[2])) if r[2] else end
            if not 0<=start<=end<len(body):h.send_error(416);return True
            status=206
        h.send_response(status);h.send_header('Content-Type',typ);h.send_header('Accept-Ranges','bytes');h.send_header('Content-Length',str(end-start+1));h.send_header('Cache-Control','no-store')
        if status==206:h.send_header('Content-Range',f'bytes {start}-{end}/{len(body)}')
        h.end_headers();h.wfile.write(body[start:end+1])
    except (BrokenPipeError,ConnectionResetError):pass
    except Exception as e:h.send_error(404,str(e)[:120])
    return True
HTML="""<!doctype html><html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>CC Weighted Album Review</title><style>
body{background:#101117;color:#eee;font:15px system-ui;max-width:1100px;margin:0 auto;padding:24px}a{color:#c2d2ff}p{color:#c1c5d0;line-height:1.5}input,button,select{font:inherit;padding:10px;border-radius:8px;border:1px solid #565969}input,select{background:#191b25;color:#eee}button{background:#eee;color:#111;font-weight:600;cursor:pointer}#url{width:min(85%,650px)}article{background:#1a1c26;border:1px solid #3a3d4b;border-radius:13px;padding:16px;margin:14px 0}audio{width:100%;max-width:340px;display:block;margin:7px 0}label{display:inline-block;margin:8px 12px 8px 0}input[type=number]{width:76px}small{color:#c1c5d0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px}.take{border:1px solid #3a3d4b;padding:12px;border-radius:8px}.take h3{margin:0 0 8px}.summary{font-size:17px}#msg{white-space:pre-wrap}</style><a href="/">Downloader</a><h1>Weighted Album Review</h1><p>Actual chorus comparisons, automated rhythmic and production evidence, and explicit listening judgments. The 25/25/25/10/10/5 rubric is applied only after all criteria have scores.</p><input id=url placeholder="Suno album or playlist URL"><button id=load>Load analysis</button><p id=msg></p><main id=main></main><script>
const token='TOKEN_PLACEHOLDER';const $=id=>document.getElementById(id);$('url').value=new URLSearchParams(location.search).get('url')||'';const num=v=>v==null?'Not measured':Number(v).toFixed(2);async function api(action,payload){let r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-CC-Token':token},body:JSON.stringify({action,...payload})});let x=await r.json();if(!r.ok)throw Error(x.error);return x}
function node(tag,text,parent){let e=document.createElement(tag);if(text!=null)e.textContent=text;parent.append(e);return e}
function render(d){let main=$('main');main.textContent='';node('p',d.method,main);node('p',d.auto_screen_method,main);node('p',d.track_count+' takes · '+d.chorus_count+' chorus sections · '+d.vocal_diagnostics_count+' vocal diagnostics · '+d.chorus_aesthetics_count+' enjoyment analyses',main);for(let g of d.groups){let article=node('article',null,main);node('h2',g.song,article);let win=g.takes.find(t=>t.id===g.final_winner);node('p',win?'Weighted winner: '+win.title+' · '+num(win.final_score):'No final winner — incomplete weighted review.',article);let auto=g.takes.find(t=>t.id===g.auto_screen_winner);node('p',auto?'Automated screening pick: '+auto.title+' · '+num(auto.auto_screen):'Automatic screening pending comparable model evidence.',article);let grid=node('div',null,article);grid.className='grid';for(let t of g.takes){let card=node('section',null,grid);card.className='take';let h=node('h3',t.title+(t.current?' · current album':''),card);node('p','Danceability '+num(t.scores.danceability)+' · production proxy '+num(t.scores.production)+' · BPM '+num(t.bpm),card);node('p','Hook recurrence '+num(t.recurrence)+' · chorus lift '+num(t.lift_db)+' dB · provisional auto screen '+num(t.auto_screen),card);node('p','ASR chorus agreement '+(t.chorus_asr_agreement==null?'Not measured':(100*t.chorus_asr_agreement).toFixed(1)+'%')+' · predicted enjoyment '+num(t.chorus_audiobox?.CE),card);let s=node('select',null,card);for(let i=0;i<t.choruses.length;i++){let a=node('option','Chorus '+(i+1)+' · '+Math.floor(t.choruses[i].start/60)+':'+String(Math.floor(t.choruses[i].start%60)).padStart(2,'0'),s);a.value=i}if(t.vocal_pitch){let a=node('option','Isolated first chorus vocal',s);a.value='vocals'}let audio=node('audio',null,card);audio.controls=true;audio.preload='none';function select(){audio.src='/review/audio/'+d.job+'/'+t.id+'/'+s.value}if(s.options.length){select();s.onchange=select}else{s.disabled=true;audio.hidden=true}let link=node('a','Listen to full take on Suno',card);link.href='https://suno.com/song/'+t.id;link.target='_blank';link.rel='noopener';let form=node('div',null,card);let fields={};for(let [k,label] of [['catchiness','Catchiness (25%)'],['vocals','Vocal delivery (25%)'],['arrangement','Arrangement (10%)'],['lyrics','Lyrical accuracy (5%)']]){let l=node('label',label+' ',form);let i=node('input',null,l);i.type='number';i.min=0;i.max=100;i.step=1;i.placeholder='—';i.value=t.scores[k]??'';fields[k]=i}let score=node('p','Coverage '+t.coverage+'% · final '+num(t.final_score),card);let b=node('button','Save listening scores',card);b.onclick=async()=>{let ratings={};for(let [k,i] of Object.entries(fields)){if(i.value!==''&&!i.checkValidity()){i.reportValidity();return}ratings[k]=i.value===''?null:Number(i.value)}b.disabled=true;try{let updated=await api('review_save',{job:d.job,id:t.id,ratings});let g2=updated.groups.find(x=>x.song===g.song),t2=g2.takes.find(x=>x.id===t.id);score.textContent='Coverage '+t2.coverage+'% · final '+num(t2.final_score);let w=g2.takes.find(x=>x.id===g2.final_winner);article.querySelector('p').textContent=w?'Weighted winner: '+w.title+' · '+num(w.final_score):'No final winner — incomplete weighted review.';$('msg').textContent='Listening scores saved. Report updated.'}catch(e){$('msg').textContent=e.message}finally{b.disabled=false}}}}}
$('load').onclick=async()=>{let b=$('load');b.disabled=true;$('msg').textContent='Loading local evidence…';try{let d=await api('review_load',{url:$('url').value});render(d);$('msg').textContent='Evidence loaded. Missing musical judgments are explicitly unscored.'}catch(e){$('msg').textContent=e.message}finally{b.disabled=false}};if($('url').value)$('load').click();
</script></html>"""

