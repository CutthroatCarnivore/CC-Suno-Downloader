"""Local adapter for the installed Suno Toolkit MuQ worker. Personal style evaluation only."""
import array,hashlib,json,math,mimetypes,re,secrets,shutil,subprocess,sys,threading,urllib.parse,wave
import final_cut
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'MuQ'
JOBS={}
MUTEX=threading.Lock()
DEFAULT_BRIEF="Describe your intended genre, vocal style, groove, arrangement and production."
MODEL_NAME="OpenMuQ/MuQ-MuLan-large (Toolkit FP16-storage ONNX)"
LICENSE="CC BY-NC 4.0 model weights; personal/noncommercial style evaluation only. Confirm licensing before using the model for commercial release decisions."
def get_model_manifest():
    p=ROOT/'model_manifest.json'
    if not p.exists():raise ValueError("MuQ model cache extraction has not completed.")
    return json.loads(p.read_text())
def make_excerpt(src,dst):
    key=hashlib.sha256((str(src)+str(src.stat().st_size)+str(src.stat().st_mtime_ns)).encode()).hexdigest()
    p=dst/(key+'.wav')
    if p.is_file():return p
    r=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-threads','1','-i',str(src),'-vn','-ac','1','-ar','24000','-t','600','-f','s16le','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=True)
    a=array.array('h');a.frombytes(r.stdout)
    if sys.byteorder!='little':a.byteswap()
    rate=24000;n=min(len(a),rate*30)
    if n==0:raise ValueError('Empty WAV')
    if len(a)>n:
        db=[]
        for i in range(0,len(a)-rate+1,rate):
            block=a[i:i+rate]
            db.append(10*math.log10(sum(v*v for v in block)/rate/(32768**2)+1e-10))
        start=max(range(max(1,len(db)-29)),key=lambda i:sum(db[i:i+30]))*rate
    else:start=0
    with wave.open(str(p),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate)
        w.writeframes(r.stdout[start*2:(start+n)*2])
    return p
def prepare(s,data,brief):
    if not isinstance(brief,str) or not brief.strip() or len(brief)>1500:raise ValueError('Enter a style brief (1–1500 characters).')
    desc=get_model_manifest();folder=s.folder(data)
    paths={};tracks=[];cache=ROOT/'excerpts';cache.mkdir(exist_ok=True)
    for t in data['tracks']:
        p=folder/(s.safe(t['title'])+' ['+t['id'][:8]+'].wav')
        if not p.is_file():raise ValueError('Missing WAV: '+t['title'])
        paths[t['id']]=make_excerpt(p,cache)
        tracks.append({'id':t['id'],'title':t['title']})
    job=secrets.token_hex(16)
    with MUTEX:JOBS[job]={'folder':folder,'paths':paths,'data':data,'brief':brief,'tracks':tracks}
    return {'job':job,'tracks':tracks,'brief':brief,'models':{d['id']:'/muq/models/'+d['filename'] for d in desc if d['id'] in ('audio','text','frontend','tokenizer')},'worker':'/muq/src/song-loop/muq/worker.js','model':MODEL_NAME,'license':LICENSE}
def save(job,scores,diagnostics):
    if job not in JOBS:raise ValueError('Unknown scan job')
    j=JOBS[job];expected={x['id'] for x in j['tracks']}
    if not isinstance(scores,list) or len(scores)!=len(expected):raise ValueError('Incomplete MuQ result')
    vals={}
    for row in scores:
        id=row.get('clipId');v=row.get('styleSimilarity')
        if id not in expected or id in vals or not isinstance(v,(int,float)) or not math.isfinite(v) or not -1<=v<=1:raise ValueError('Invalid MuQ result')
        vals[id]=v
    if set(vals)!=expected:raise ValueError('Incomplete MuQ result')
    p=j['folder'];tech=json.loads((p/'best_version_picker.json').read_text()) if (p/'best_version_picker.json').is_file() else None
    rows=[{**t,'style_similarity':vals[t['id']]} for t in j['tracks']]
    groups=[]
    if tech and {t['id'] for g in tech['groups'] for t in g['takes']}!={t['id'] for t in j['tracks']}:tech=None
    if tech:
        for g in tech['groups']:
            takes=[t for t in g['takes'] if t['id'] in vals]
            if not takes:continue
            order=sorted(takes,key=lambda t:vals[t['id']],reverse=True);best=order[0]
            gap=vals[best['id']]-vals[order[1]['id']] if len(order)>1 else None
            groups.append({'song':g['song'],'technical_winner':g['album_winner'],'style_winner':best['id'],'style_winner_title':best['title'],'gap':gap,'style_tie':gap is not None and gap<.02,'takes':[{'id':t['id'],'title':t['title'],'style_similarity':vals[t['id']],'technical_score':t.get('album_score')} for t in order]})
    result={'title':j['data']['title'],'model':MODEL_NAME,'license':LICENSE,'brief':j['brief'],'method':'Original Toolkit worker: loudest 30-second mono excerpt, 24 kHz, three 10-second chunks, text/audio cosine similarity. A difference below 0.02 is a style tie. This is not a subjective listening score. Technical recommendations are retained separately.','diagnostics':diagnostics,'tracks':rows,'groups':groups}
    (p/'muq_style_scan.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    md=['# '+result['title']+' — Agentic Loop style scan','',MODEL_NAME,LICENSE,'',result['method'],'','Style brief: '+j['brief'],'','| Song | MuQ style pick | Similarity | Gap | Technical pick |','|---|---|---:|---:|---|']
    for g in groups:
        techname=next((t['title'] for t in g['takes'] if t['id']==g['technical_winner']),'Unavailable')
        gap='—' if g['gap'] is None else f"{g['gap']:.4f}"+(' (tie)' if g['style_tie'] else '')
        md.append(f"| {g['song']} | {g['style_winner_title']} | {g['takes'][0]['style_similarity']:.4f} | {gap} | {techname} |")
    (p/'muq_style_scan.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    if tech:result['final_cut']=final_cut.report(p)
    return result
def serve(h,body,typ):
    if isinstance(body,str):body=body.encode()
    h.send_response(200)
    h.send_header('Content-Type',typ);h.send_header('Content-Length',str(len(body)));h.send_header('Cache-Control','no-store')
    h.send_header('Cross-Origin-Opener-Policy','same-origin');h.send_header('Cross-Origin-Embedder-Policy','require-corp');h.send_header('Cross-Origin-Resource-Policy','same-origin')
    h.end_headers();h.wfile.write(body)
def handle_get(h,s):
    url=urllib.parse.urlsplit(h.path);path=urllib.parse.unquote(url.path)
    if not path.startswith('/muq'):return False
    if h.headers.get('Host') not in ('127.0.0.1:8768','localhost:8768'):
        h.send_error(403);return True
    if path in ('/muq','/muq/'):
        serve(h,HTML.replace('TOKEN_PLACEHOLDER',s.TOKEN).replace('DEFAULT_BRIEF_PLACEHOLDER',DEFAULT_BRIEF),'text/html; charset=utf-8');return True
    if path=='/muq/client.js':
        serve(h,JS,'text/javascript; charset=utf-8');return True
    f=None
    if path.startswith('/muq/excerpt/'):
        parts=path.split('/')
        if len(parts)==5:
            job,id=parts[3],parts[4];f=JOBS.get(job,{}).get('paths',{}).get(id)
    elif path.startswith('/muq/models/'):
        name=path.rsplit('/',1)[-1]
        if name in {d['filename'] for d in get_model_manifest()}:f=ROOT/'models'/name
    elif path=='/muq/src/song-loop/muq/worker.js':
        f=ROOT/'src/song-loop/muq/worker.js'
    elif path.startswith('/muq/vendor/muq-onnxruntime/'):
        name=path.rsplit('/',1)[-1]
        if name in ('ort.webgpu.min.mjs','ort-wasm-simd-threaded.jsep.mjs','ort-wasm-simd-threaded.jsep.wasm'):f=ROOT/'vendor/muq-onnxruntime'/name
    if f is None or not f.is_file():h.send_error(404);return True
    typ='application/wasm' if f.suffix=='.wasm' else 'text/javascript' if f.suffix in ('.js','.mjs') else 'application/octet-stream'
    h.send_response(200);h.send_header('Content-Type',typ);h.send_header('Content-Length',str(f.stat().st_size));h.send_header('Cross-Origin-Resource-Policy','same-origin');h.send_header('Cross-Origin-Embedder-Policy','require-corp');h.send_header('Cache-Control','no-store');h.end_headers()
    try:
        with f.open('rb') as inp:shutil.copyfileobj(inp,h.wfile,1024*1024)
    except (BrokenPipeError,ConnectionResetError):pass
    return True
HTML="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>CC Agentic Loop Style Scan</title><style>body{background:#101117;color:#eee;font:15px system-ui;max-width:1000px;margin:auto;padding:32px}p{color:#bac0d0;line-height:1.5}input,textarea,button{font:inherit;padding:12px;border-radius:9px;border:1px solid #505466;box-sizing:border-box}input,textarea{width:100%;background:#171923;color:#fff}button{margin-top:12px;background:#eee;font-weight:bold}table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #353848;text-align:left}a{color:#c2d2ff}#progress{white-space:pre-wrap}progress{width:100%}</style><a href="/">← Downloader and Best Version Picker</a><h1>Agentic Loop · MuQ style scan</h1><p>Reuse Toolkit's installed AI style ranker for downloaded recordings. Personal/noncommercial analysis only; no generation credits. Technical album picks remain separate.</p><label>Suno URL<input id=url placeholder="Paste Suno song, playlist or album URL"></label><label>Album style brief<textarea id=brief rows=5>DEFAULT_BRIEF_PLACEHOLDER</textarea></label><button id=run>Scan downloaded album</button> <button id=cancel disabled>Cancel scan</button><p id=progress>Ready.</p><progress id=bar value=0 max=100></progress><div id=results></div><script>globalThis.ccToken='TOKEN_PLACEHOLDER';</script><script src="/muq/client.js"></script>"""
JS=r"""let worker=null,active=false,cancelReject=null;const $=id=>document.getElementById(id);$('url').value=new URLSearchParams(location.search).get('url')||'';const set=x=>{$('progress').textContent=x;globalThis.ccMuqStatus=x};async function api(action,obj){const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-CC-Token':globalThis.ccToken},body:JSON.stringify({action,...obj})});const x=await r.json();if(!r.ok)throw Error(x.error);return x}async function load(url){let r=await fetch(url);if(!r.ok)throw Error('Asset unavailable: '+url);return r}
function render(x){$('results').textContent='';let p=document.createElement('p');p.textContent=x.method+' '+x.license;$('results').append(p);let t=document.createElement('table');t.innerHTML='<thead><tr><th>Song</th><th>Style winner</th><th>Cosine similarity</th><th>Gap / tie</th><th>Technical winner</th></tr></thead>';for(let g of x.groups){let row=t.insertRow();for(let v of [g.song,g.style_winner_title,g.takes[0].style_similarity.toFixed(4),g.gap==null?'—':g.gap.toFixed(4)+(g.style_tie?' · tie':''),g.takes.find(a=>a.id===g.technical_winner)?.title||'—'])row.insertCell().textContent=v}if(!x.groups.length){for(let a of x.tracks){let row=t.insertRow();row.insertCell().textContent=a.title;row.insertCell().textContent=a.style_similarity.toFixed(4)}}$('results').append(t);if(x.final_cut){let h=document.createElement('h2');h.textContent='Recommended final cut · '+x.final_cut.selected_count+' songs';$('results').append(h);let p=document.createElement('p');p.textContent=x.final_cut.rule;$('results').append(p);let a=document.createElement('table');a.innerHTML='<thead><tr><th>Selected take</th><th>Technical</th><th>AI style cosine</th><th>Reason</th></tr></thead>';for(let g of x.final_cut.tracks){let r=a.insertRow(),c=r.insertCell(),link=document.createElement('a');link.href='https://suno.com/song/'+g.id;link.textContent=g.title;link.target='_blank';link.rel='noopener';c.append(link);for(let v of [g.technical_score.toFixed(2),g.style_similarity.toFixed(4),g.why])r.insertCell().textContent=v}$('results').append(a);let d=document.createElement('button');d.textContent='Download final report (JSON)';d.onclick=()=>{let u=URL.createObjectURL(new Blob([JSON.stringify(x.final_cut,null,2)],{type:'application/json'}));let link=document.createElement('a');link.href=u;link.download='final_album_cut.json';link.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};$('results').append(d)}}
$('run').onclick=async()=>{if(active)return;active=true;$('run').disabled=true;$('cancel').disabled=false;try{set('Preparing verified local WAV excerpts…');let j=await api('muq_prepare',{url:$('url').value,brief:$('brief').value});let files={};for(let [k,v] of Object.entries(j.models)){if(!active)throw Error('Cancelled');set('Loading local model file: '+k);files[k]=await (await load(v)).blob()}let takes=[];for(let i=0;i<j.tracks.length;i++){if(!active)throw Error('Cancelled');let t=j.tracks[i];set('Loading excerpt '+(i+1)+' of '+j.tracks.length);takes.push({clipId:t.id,audio:await (await load('/muq/excerpt/'+j.job+'/'+t.id)).arrayBuffer()})}set('Initializing Toolkit MuQ model…');worker=new Worker(j.worker,{type:'module'});await new Promise((resolve,reject)=>{cancelReject=reject;worker.onerror=e=>reject(Error(e.message||'Model worker failed'));worker.onmessage=async e=>{let m=e.data;if(m.type==='progress'){let v=m.value;let n=v.takeIndex+v.chunksDone/v.chunksTotal;$('bar').value=100*n/v.takeCount;set('Analyzing '+j.tracks[v.takeIndex].title+' · '+(v.takeIndex+1)+'/'+v.takeCount+' · chunk '+v.chunksDone+'/'+v.chunksTotal)}else if(m.type==='error'){reject(Error(m.code))}else if(m.type==='result'){try{set('Saving verified model scores…');let x=await api('muq_save',{job:j.job,scores:m.result.scores,diagnostics:m.result.diagnostics});render(x);globalThis.ccMuqResult=x;$('bar').value=100;set('Complete: '+x.tracks.length+' style scores saved.');resolve()}catch(err){reject(err)}}};worker.postMessage({id:1,type:'rank',payload:{brief:j.brief,takes},files,maxTextTokens:512,noiseMargin:.02},takes.map(t=>t.audio))})}catch(e){set('Scan stopped: '+e.message)}finally{worker?.terminate();worker=null;cancelReject=null;active=false;$('run').disabled=false;$('cancel').disabled=true}};
$('cancel').onclick=()=>{if(worker)worker.terminate();if(cancelReject)cancelReject(Error('Cancelled'));worker=null;active=false;$('run').disabled=false;$('cancel').disabled=true;set('Cancelled. No new scan results saved.')};
"""

