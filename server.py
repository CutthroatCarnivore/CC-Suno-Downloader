from pathlib import Path
import sys, export_helpers, best_picker, muq_scan, weighted_review
import json, re, html, urllib.request, urllib.parse, subprocess, time, zipfile, shutil, unicodedata, threading, secrets, wave
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

import os
APP=Path(__file__).resolve().parent
BASE=Path(os.environ.get('CC_SUNO_DATA',str(Path.home()/'Music'/'CC Suno Downloads'))).expanduser().resolve()
BASE.mkdir(parents=True,exist_ok=True)
LIB='chrome-extension://cbinfbjojidpdefinlgihmogjffnldim/library.html'
SUNO={'suno.com','www.suno.com'}
TOKEN=secrets.token_urlsafe(24)
LOCK=threading.Lock()
def safe(s):
    s=unicodedata.normalize('NFC',s)
    s=re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',s).strip(' .')
    return s[:140] or 'Untitled'
def webget(url,hosts,maxbytes):
    class R(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            u=urllib.parse.urlsplit(newurl)
            if u.scheme!='https' or u.hostname not in hosts: raise ValueError('Unexpected redirect')
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    u=urllib.parse.urlsplit(url)
    if u.scheme!='https' or u.hostname not in hosts or u.username or u.password: raise ValueError('Only supported HTTPS URLs')
    opener=urllib.request.build_opener(R())
    with opener.open(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=20) as r:
        data=r.read(maxbytes+1)
        if len(data)>maxbytes: raise ValueError('Response too large')
        return r.url,data
def resolve(url):
    u=urllib.parse.urlsplit(url.strip())
    if u.hostname not in SUNO or not re.fullmatch(r'/(?:s|song|album|playlist)/[A-Za-z0-9-]+/?',u.path): raise ValueError('Paste a Suno share, song, album or playlist URL')
    final,raw=webget(url.strip(),SUNO,12000000)
    s=raw.decode('utf-8','replace'); x=s.replace('\\"','"')
    title=html.unescape(re.search(r'<title>(.*?)</title>',s,re.S).group(1)).split(' by ')[0].strip()
    kind=urllib.parse.urlsplit(final).path.split('/')[1]
    tracks={}; uuid=r'[0-9a-fA-F-]{36}'
    for m in re.finditer(r'"title":"((?:[^"\\]|\\.)*)","playCount"\s*:',x):
        b=x[m.start():m.start()+8000]
        ident=re.search(r'"id":"('+uuid+r')"',b)
        art=re.search(r'"image(?:Large)?Url":"(https://[^"]+)"',b)
        d=re.search(r'"duration":([\d.]+)',b)
        if ident:
            name=html.unescape(m.group(1))
            tag=re.search(r'"tags":"([^"]*)"',b.split('"title":',2)[1])
            tempo=re.search(r'\b(\d{2,3})\s*BPM',tag.group(1),re.I) if tag else None
            tracks.setdefault(ident.group(1),dict(id=ident.group(1),title=name,art=art.group(1) if art else '',duration=float(d.group(1)) if d else None,target_bpm=int(tempo.group(1)) if tempo else None, **({"style_prompt":tag.group(1)} if tag and tag.group(1) else {})))
    if kind=='song':
        ident=urllib.parse.urlsplit(final).path.split('/')[2]
        if ident not in tracks:
            im=re.search(r'<meta[^>]+(?:property|name)="og:image"[^>]+content="([^"]+)"',s)
            tracks={ident:dict(id=ident,title=title,art=html.unescape(im.group(1)) if im else '',duration=None)}
        else: tracks={ident:tracks[ident]}
    if not tracks: raise ValueError('No public track list exposed; no downloads started.')
    return dict(url=final,title=title,kind=kind,tracks=list(tracks.values()))
def run_as(source,*args):
    r=subprocess.run(['osascript','-e',source,'--',*args],capture_output=True,text=True,timeout=20)
    if r.returncode: raise RuntimeError(r.stderr.strip())
    return r.stdout.strip()
def browser(js):
    return run_as('''on run argv
tell application "Brave Browser"
repeat with w in windows
repeat with t in tabs of w
if URL of t is "'''+LIB+'''" then
return execute t javascript (item 1 of argv)
end if
end repeat
end repeat
error "Open Suno Toolkit Library in Brave first."
end tell
end run''',js)
def open_library():
    subprocess.run(['open','-a','Brave Browser',LIB],check=True)
def _visible_ids():
    return json.loads(browser('''JSON.stringify([...document.querySelectorAll("tr[data-id]")].map(e=>e.dataset.id))'''))
def _show_all_songs():
    # Fallback when the Toolkit's copy of an album/playlist is missing or stale: newest songs list.
    browser('''(()=>{let b=[...document.querySelectorAll("button")].find(e=>/^All songs/.test(e.innerText.trim()));if(!b)throw Error("All songs unavailable");b.click();let q=document.querySelector("#lib-query");if(q){q.value="";q.dispatchEvent(new Event("input",{bubbles:true}))}return "OK"})()''')
    time.sleep(2)
def prepare(data):
    ids=[t['id'] for t in data['tracks']]
    expected=json.dumps(ids)
    try: browser('location.href')
    except Exception:
        open_library()
        time.sleep(2)
    if len(ids)>1:
        title=json.dumps(data['title'])
        res=browser('''(()=>{let name='''+title+''';let candidates=[...document.querySelectorAll("button")].filter(e=>e.innerText.trim()===name||e.innerText.trim().endsWith("] "+name));if(candidates.length!==1)return "No unique matching Toolkit playlist";candidates[0].click();return "OK"})()''')
        if res!='OK': _show_all_songs()
        else:
            time.sleep(1)
            if not set(ids).issubset(set(_visible_ids())): _show_all_songs()  # Toolkit playlist cache is stale
    else:
        browser('''(()=>{let b=[...document.querySelectorAll("button")].find(e=>/^All songs/.test(e.innerText));b?.click();let q=document.querySelector("#lib-query");if(!q)throw Error("Search unavailable");q.value='''+json.dumps(ids[0])+''';q.dispatchEvent(new Event("input",{bubbles:true}));return "OK"})()''')
    time.sleep(1)
    result=json.loads(browser('''JSON.stringify([...document.querySelectorAll("tr[data-id]")].map(e=>e.dataset.id))'''))
    if not set(ids).issubset(set(result)): raise ValueError(f'Only {len(set(ids)&set(result))} of {len(ids)} tracks visible (playlist and All songs). Click Update in the Toolkit library and retry.')
    return browser('''(()=>{const wanted=new Set('''+expected+''');for(let row of document.querySelectorAll("tr[data-id]")){let c=row.querySelector("input[type=checkbox]");if(c&&c.checked!==wanted.has(row.dataset.id))c.click()}let selected=[...document.querySelectorAll("tr[data-id] input:checked")].map(e=>e.closest("tr").dataset.id);if(selected.length!==wanted.size||selected.some(x=>!wanted.has(x)))throw Error("Selection mismatch");let b=document.querySelector("#lib-download-selected");if(!b||b.disabled)throw Error("Download unavailable");if(!b.title.includes("WAV")){document.querySelector("#lib-download-menu-button").click();document.querySelector("button[data-format=wav]")?.click()}return JSON.stringify({selected:selected.length,format:b.title})})()''')
def folder(data):
    p=BASE/safe(data['title'])
    if p==APP: raise ValueError('Reserved destination')
    if p.is_symlink():raise ValueError('Symlink destination not supported')
    p.mkdir(exist_ok=True)
    return p
def valid_lrc(p):
    try:
        times=[int(a)*60+float(b) for a,b in re.findall(r'^\[(\d+):(\d+(?:\.\d+)?)\]',p.read_text(encoding='utf-8-sig'),re.M)]
        return len(times)>=2 and times==sorted(times)
    except: return False
def status(data):
    p=folder(data); out=[]
    for t in data['tracks']:
        stem=safe(t['title'])+' ['+t['id'][:8]+']'
        w=p/(stem+'.wav'); l=p/(stem+'.lrc'); art=[p/(stem+e) for e in ('.jpg','.png')]
        try:
            with wave.open(str(w)) as f: wav_ok=f.getnframes()>0 and f.getnchannels()>0
        except: wav_ok=False
        out.append({**t,'wav':wav_ok,'lrc':export_helpers.lrc_ok(sys.modules[__name__],l,t),'art_ok':any(q.is_file() and q.stat().st_size>0 for q in art)})
    return out
def art_export(data):
    p=folder(data)
    for t in data['tracks']:
        stem=safe(t['title'])+' ['+t['id'][:8]+']'
        if any((p/(stem+e)).exists() for e in ('.jpg','.png')) or not t['art']: continue
        try:
            _,b=webget(t['art'],{'cdn1.suno.ai','cdn2.suno.ai','cdn.suno.ai'},15000000)
            ext='.jpg' if b.startswith(b'\xff\xd8\xff') else '.png' if b.startswith(b'\x89PNG\r\n\x1a\n') else None
            if ext:
                with (p/(stem+ext)).open('xb') as f:f.write(b)
        except Exception: pass
def import_zip(data,archive):
    p=folder(data); tracks=data['tracks']
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if not info.filename.lower().endswith('.wav'):continue
            name=Path(info.filename).stem
            name=re.sub(r'^\d+\s*-\s*','',name)
            suffix=os.environ.get('CC_TOOLKIT_ARTIST_SUFFIX','').strip()
            if suffix:name=re.sub(r'\s*-\s*'+re.escape(suffix)+r'$','',name,flags=re.I)
            name=unicodedata.normalize('NFC',name)
            matches=[t for t in tracks if export_helpers.file_key(t['title'])==export_helpers.file_key(name)]
            if len(matches)!=1: continue
            t=matches[0]; dst=p/(safe(t['title'])+' ['+t['id'][:8]+'].wav')
            if dst.exists():continue
            tmp=dst.with_suffix('.part')
            if tmp.exists():continue
            if info.file_size>200_000_000:continue
            with z.open(info) as src,tmp.open('xb') as dest: shutil.copyfileobj(src,dest)
            try:
                with wave.open(str(tmp)) as f:
                    if not f.getnframes(): raise ValueError('Empty WAV')
                    if t['duration'] and abs(f.getnframes()/f.getframerate()-t['duration'])>5: raise ValueError('Duration mismatch')
                tmp.rename(dst)
            except Exception: tmp.unlink(missing_ok=True)
def manifest(data):
    p=folder(data); rows=status(data)
    result={**data,'tracks':rows,'complete':all(t['wav'] and t['lrc'] and t['art_ok'] for t in rows),'wav_source':'Toolkit 16-bit WAV; source fidelity not independently verified'}
    (p/'cc_export_manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    return result
HTML='''<!doctype html><html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>CC Suno Downloader</title><style>
body{background:#101117;color:#ebedf2;font:15px system-ui;margin:auto;max-width:980px;padding:32px}h1{font-size:30px;margin-bottom:8px}p{color:#b5bac8;line-height:1.6}main{background:#1b1d27;border:1px solid #353848;border-radius:18px;padding:24px;margin-top:24px}input,button{box-sizing:border-box;font:inherit;padding:12px;border-radius:9px;border:1px solid #444859}input{background:#101117;color:white;width:100%}button{background:#e8eaf0;color:#111;font-weight:700;cursor:pointer;margin:8px 8px 8px 0}button:disabled{opacity:.4}table{width:100%;border-collapse:collapse;text-align:left}td,th{padding:9px;border-bottom:1px solid #353848}td:not(:first-child),th:not(:first-child){text-align:center}.ok{color:#83d9a5}.missing{color:#f3c183}#msg{white-space:pre-wrap}small{color:#b5bac8}</style><h1>CC Suno Downloader</h1><p>Local, signed-in Brave export · WAV + synchronized LRC + original artwork required.</p><main><label>Suno album, playlist, or song URL<input id=url placeholder="https://suno.com/s/…"></label><button id=export>Download WAV + LRC + artwork</button><button id=preview>Inspect URL</button><button id=refresh disabled>Verify bundle</button><button id=picker>Best Version Picker</button><p><a style="color:#c2d2ff" id="muqLink" href="/muq/">Agentic Loop · AI style scan</a></p><button id=chorus>Chorus &amp; Danceability Analysis</button><button id=vocals>Chorus Vocal Diagnostics</button><button id=aesthetics>AI Chorus Enjoyment</button><button id=review>Weighted Album Review</button><button id=deep>Deep Audio Analysis</button><button id=muse>Full-song AI Critiques</button><p id=msg>All three assets are required for a complete bundle. LRC files must be genuine timed lyrics; missing files are flagged.</p><div id=report></div><div id=picks></div><hr><p>Import an existing Toolkit WAV ZIP from the current download folder by filename. No archives are deleted.</p><input id=zip placeholder="Toolkit archive filename"><button id=import disabled>Import WAV archive</button></main><script>
const token='TOKEN_PLACEHOLDER';let current=null;document.querySelector('#muqLink').onclick=e=>{e.preventDefault();location.href='/muq/?url='+encodeURIComponent(document.querySelector('#url').value)};
async function call(action,extra={}){let r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-CC-Token':token},body:JSON.stringify({action,url:document.querySelector('#url').value,...extra})});let x=await r.json();if(!r.ok)throw Error(x.error);return x}
function show(data){current=data;let box=document.querySelector('#report');box.textContent='';let h=document.createElement('h2');h.textContent=data.title+' · '+data.tracks.length+' tracks';box.append(h);let tbl=document.createElement('table');tbl.innerHTML='<thead><tr><th>Track</th><th>WAV</th><th>LRC</th><th>Art</th></tr></thead>';for(let t of data.tracks){let row=tbl.insertRow();row.insertCell().textContent=t.title;for(let v of [t.wav,t.lrc,t.art_ok]){let c=row.insertCell();c.textContent=v?'Ready':'Missing';c.className=v?'ok':'missing'}}box.append(tbl);for(let id of ['export','refresh','import'])document.querySelector('#'+id).disabled=false}
function showPicks(x){let b=document.querySelector('#picks');b.textContent='';let h=document.createElement('h2');h.textContent='Recommended final cut · '+x.song_count+' songs';b.append(h);let p=document.createElement('p');p.textContent=x.method;b.append(p);if(x.identity_method){let n=document.createElement('p');n.textContent=x.identity_method;b.append(n)}if(x.identity_review_required){let n=document.createElement('p');n.textContent='Composition identity review required: source pairing or arrangement evidence is uncertain. Do not remove recordings until reviewed.';b.append(n)}let tbl=document.createElement('table');tbl.innerHTML='<thead><tr><th>Album selection &amp; reason</th><th>Stamina selection</th></tr></thead>';for(let g of x.groups){let r=tbl.insertRow(),c=r.insertCell(),w=g.takes.find(t=>t.id===g.album_winner),s=g.takes.find(t=>t.id===g.stamina_winner);if(w){let a=document.createElement('a');a.href=w.song_url;a.target='_blank';a.rel='noopener';a.style.color='#c2d2ff';a.textContent=w.title+' · '+w.album_score.toFixed(1);c.append(a)}else c.textContent=g.song+' — no verified audio';for(let why of g.album_reason){let p=document.createElement('p');p.textContent=why;c.append(p)}let d=document.createElement('details'),sum=document.createElement('summary');sum.textContent='All takes';d.append(sum);for(let t of g.takes){let p=document.createElement('p');p.textContent=t.title+': '+(t.error||('album '+t.album_score+' / stamina '+t.stamina_score))+(t.identity?.review_required?' · identity review needed':'');d.append(p)}c.append(d);r.insertCell().textContent=s?s.title+' · '+s.stamina_score.toFixed(1):'Unavailable'}b.append(tbl)}
function showDeep(x){let b=document.querySelector('#picks');b.textContent='';let h=document.createElement('h2');h.textContent='Deep Audio Analysis · '+(x.complete?'complete':'partial');b.append(h);let p=document.createElement('p');p.textContent=x.method;b.append(p);for(let g of x.groups){let w=g.takes.find(t=>t.id===g.album_winner),h=document.createElement('h3');h.textContent=w?w.title+' · '+w.deep_album_score:g.song+' · pending';b.append(h);for(let why of g.album_reason){let p=document.createElement('p');p.textContent=why;b.append(p)}for(let t of g.takes){if(!t.audiobox&&!t.musecritic)continue;let p=document.createElement('p');p.textContent=t.title+' — '+(t.audiobox?'enjoyment '+t.audiobox.CE.toFixed(2)+' / production '+t.audiobox.PQ.toFixed(2):Object.entries(t.musecritic).map(([k,v])=>k+' '+v.toFixed(2)).join(' / '))+' / combined '+t.deep_album_score;b.append(p)}}}
function showChorus(x,vocals){let b=document.querySelector('#picks');b.textContent='';let h=document.createElement('h2');h.textContent='Chorus & danceability · '+x.track_count+' takes';b.append(h);let p=document.createElement('p');p.textContent=x.method;b.append(p);let tbl=document.createElement('table');tbl.innerHTML='<thead><tr><th>Song / version</th><th>Danceability</th><th>Chorus recurrence</th><th>Chorus lift</th><th>Vocal diagnostics</th></tr></thead>';for(let g of x.groups){for(let t of g.takes){let row=tbl.insertRow(),c=row.insertCell(),a=document.createElement('a');a.href='https://suno.com/song/'+t.id;a.target='_blank';a.rel='noopener';a.style.color='#c2d2ff';a.textContent=t.title+(t.id===g.dance_winner?' · dance pick':'');c.append(a);let v=vocals?.tracks?.[t.id];for(let q of [t.danceability_heuristic?.toFixed(1)??'—',t.chorus_mix_recurrence?.toFixed(3)??'—',t.chorus_lift_db==null?'—':t.chorus_lift_db.toFixed(1)+' dB',v?.pitch?('Voiced '+Math.round(100*v.pitch.voiced_fraction)+'%; ASR agreement '+(v.asr_text_agreement==null?'—':Math.round(100*v.asr_text_agreement)+'%')):(v?.error||'Not evaluated')])row.insertCell().textContent=q;let details=document.createElement('small');details.textContent=(t.choruses||[]).map(a=>Math.floor(a.start/60)+':'+String(Math.floor(a.start%60)).padStart(2,'0')).join(' · ');c.append(document.createElement('br'),details)}}b.append(tbl);let note=document.createElement('p');note.textContent='Chorus recurrence and lift are measurable hook-related proxies, not catchiness scores. Vocal diagnostics do not establish singer identity, emotion or artistic delivery. Compare the song links by ear before changing a public album.';b.append(note)}
async function act(action,extra){let m=document.querySelector('#msg');m.textContent=action==='deep'?'Analyzing audio locally. Keep this tab open; cached tracks are reused. This may take several minutes.':'Working…';try{let x=await call(action,extra);if(x.tracks)show(x);if(x.picker)showPicks(x.picker);if(x.deep)showDeep(x.deep);if(x.chorus)showChorus(x.chorus,x.vocals);m.textContent=x.message||('Bundle complete: '+(x.complete?'YES':'NO')+' · '+(x.tracks?.length||0)+' tracks')}catch(e){m.textContent=e.message}}
document.querySelector('#picker').onclick=()=>act('picker');document.querySelector('#deep').onclick=()=>act('deep');document.querySelector('#chorus').onclick=()=>act('chorus');document.querySelector('#vocals').onclick=()=>act('vocals');document.querySelector('#aesthetics').onclick=()=>act('aesthetics');document.querySelector('#review').onclick=()=>{location.href='/review/?url='+encodeURIComponent(document.querySelector('#url').value)};document.querySelector('#muse').onclick=()=>act('muse');document.querySelector('#preview').onclick=()=>act('preview');document.querySelector('#export').onclick=()=>act('export');document.querySelector('#refresh').onclick=()=>act('verify');document.querySelector('#import').onclick=()=>act('import',{archive:document.querySelector('#zip').value});
</script></html>'''
class Handler(BaseHTTPRequestHandler):
    def respond(self,obj,code=200):
        b=json.dumps(obj,ensure_ascii=False).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',len(b));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:8768','localhost:8768'):self.send_error(403);return
        if weighted_review.http_get(self,sys.modules[__name__]):return
        if muq_scan.handle_get(self,sys.modules[__name__]):return
        if self.path!='/':self.send_error(404);return
        b=HTML.replace('TOKEN_PLACEHOLDER',TOKEN).encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',len(b));self.send_header('Cache-Control','no-store');self.send_header('X-Frame-Options','DENY');self.end_headers();self.wfile.write(b)
    def do_POST(self):
        if self.path!='/api' or self.headers.get('X-CC-Token')!=TOKEN or self.headers.get('Host') not in ('127.0.0.1:8768','localhost:8768'):self.send_error(403);return
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n>20000:raise ValueError('Request too large')
            obj=json.loads(self.rfile.read(n))
            if obj['action']=='review_save':
                self.respond(weighted_review.save(obj['job'],obj['id'],obj['ratings']));return
            if obj['action']=='muq_save':
                self.respond(muq_scan.save(obj['job'],obj['scores'],obj.get('diagnostics',{})));return
            data=resolve(obj['url'])
            if obj['action']=='review_load':
                self.respond(weighted_review.open_review(folder(data),{t['id'] for t in data['tracks']}));return
            if obj['action']=='muq_prepare':
                me=sys.modules[__name__]
                target=folder(data); existing=target/'best_version_picker.json'
                old=json.loads(existing.read_text()) if existing.is_file() else None
                expected={t['id'] for t in data['tracks']}
                if not old or {t['id'] for g in old['groups'] for t in g['takes']}!=expected:
                    best_picker.run(me,data)
                self.respond(muq_scan.prepare(me,data,obj['brief']));return
            with LOCK:
                if obj['action']=='export':
                    me=sys.modules[__name__]
                    export_helpers.wav_export(me,data)
                    art_export(data)
                    errors=export_helpers.lyrics_export(me,data)
                    result=manifest(data)
                    result['picker']=best_picker.run(me,data)
                    result['message']=('All required files verified.' if result['complete'] else 'Bundle incomplete; review missing assets.')+ ('\n'+'\n'.join(errors) if errors else '')
                elif obj['action'] in ('chorus','vocals','aesthetics'):
                    target=folder(data); deep=APP/'DeepAnalysis'
                    # Retain and compare the original version set if the current collection was curated.
                    archive=target/'Analysis Archive/Original takes'
                    base=archive if (archive/'best_version_picker.json').is_file() else target
                    techfile=base/'best_version_picker.json'
                    ids={t['id'] for t in data['tracks']}
                    if not techfile.is_file() or not ids.issubset({t['id'] for g in json.loads(techfile.read_text())['groups'] for t in g['takes']}):
                        best_picker.run(sys.modules[__name__],data)
                        if base!=target:raise ValueError('Collection has new recordings outside original archive; use a new collection folder for comparison.')
                    report=target/'chorus_dance_report.json'
                    if obj['action']=='chorus' or not report.is_file():
                        r=subprocess.run([str(deep/'.venv/bin/python'),str(deep/'chorus_dance.py'),str(target)],capture_output=True,text=True,timeout=1800)
                        if r.returncode:raise ValueError('Chorus analysis failed: '+r.stderr[-1200:])
                    result={'chorus':json.loads(report.read_text())}
                    vc=target/'chorus_vocal_diagnostics.json'
                    if obj['action']=='vocals':
                        py=Path(os.environ.get('CC_DEMUCS_PYTHON',str(APP/'DeepAnalysis'/'vocals-venv/bin/python'))).expanduser()
                        if not py.is_file():raise ValueError('Cached HTDemucs environment is unavailable.')
                        r=subprocess.run([str(py),str(deep/'chorus_vocals.py'),str(target)],capture_output=True,text=True,timeout=7200)
                        if r.returncode:raise ValueError('Vocal diagnostics failed: '+r.stderr[-1200:])
                    if obj['action']=='aesthetics':
                        import os
                        env={**os.environ,'HF_HUB_OFFLINE':'1','PYTORCH_ENABLE_MPS_FALLBACK':'1'}
                        r=subprocess.run([str(deep/'.venv/bin/python'),str(deep/'chorus_aesthetics.py'),str(target)],capture_output=True,text=True,env=env,timeout=7200)
                        if r.returncode:raise ValueError('Chorus enjoyment analysis failed: '+r.stderr[-1200:])
                    if vc.is_file():result['vocals']=json.loads(vc.read_text())
                    weighted_review.report(target,ids)
                    result['message']='Chorus and danceability report: '+str(result['chorus']['track_count'])+' source recordings. Vocal and hook limitations are shown explicitly.'
                elif obj['action']=='muse':
                    result=manifest(data)
                    target=folder(data)
                    if not (target/'musecritic_audio_cache.json').exists():raise ValueError('No full-song critiques yet. Run the optional MuseCritic worker on a compatible GPU machine; see DeepAnalysis/README.md.')
                    sys.path.insert(0,str(APP/'DeepAnalysis')) if str(APP/'DeepAnalysis') not in sys.path else None
                    import muse_report
                    result['deep']=muse_report.report(target)
                    result['message']='Full-song critique report loaded. Missing groups are flagged.'
                elif obj['action']=='deep':
                    result=manifest(data)
                    target=folder(data)
                    if not (target/'best_version_picker.json').exists():best_picker.run(sys.modules[__name__],data)
                    deep=APP/'DeepAnalysis'
                    py=deep/'.venv/bin/python'
                    if not py.exists():raise ValueError('Run Setup Deep Analysis.command first.')
                    log=target/'deep_analysis.log'
                    import os
                    env={**os.environ,'HF_HOME':str(deep/'cache/huggingface'),'TORCH_HOME':str(deep/'cache/torch'),'PYTORCH_ENABLE_MPS_FALLBACK':'1','HF_HUB_OFFLINE':'1'}
                    with log.open('a',encoding='utf-8') as f:
                        r=subprocess.run([str(py),str(deep/'analyze.py'),str(target)],stdout=f,stderr=subprocess.STDOUT,env=env,timeout=7200)
                    if r.returncode:raise ValueError('Deep analysis failed; see '+str(log))
                    result['deep']=json.loads((target/'deep_version_picker.json').read_text())
                    result['message']='Deep audio analysis finished. '+('All groups scored.' if result['deep']['complete'] else 'Some groups remain incomplete.')
                elif obj['action']=='picker':
                    result=manifest(data);result['picker']=best_picker.run(sys.modules[__name__],data)
                    result['message']='Best Version Picker finished. Review provisional selections and listen to close calls.'
                elif obj['action']=='import':
                    filename=obj['archive']
                    if Path(filename).name!=filename or not filename.lower().endswith('.zip'):raise ValueError('Enter archive filename only')
                    archive=export_helpers.download_folder(sys.modules[__name__])/filename
                    import_zip(data,archive);result=manifest(data)
                elif obj['action'] in ('preview','verify'):result=manifest(data)
                else:raise ValueError('Unknown action')
            self.respond(result)
        except Exception as e:self.respond({'error':str(e)},400)
if __name__=='__main__':
    import sys
    if len(sys.argv)>1 and sys.argv[1]!='--open':
        d=resolve(sys.argv[1]);print(json.dumps(manifest(d),ensure_ascii=False,indent=2))
    else:
        httpd=ThreadingHTTPServer(('127.0.0.1',8768),Handler)
        print('CC Suno Downloader: http://127.0.0.1:8768/',flush=True)
        if '--open' in sys.argv: subprocess.run(['open','-a','Brave Browser','http://127.0.0.1:8768/'])
        httpd.serve_forever()

