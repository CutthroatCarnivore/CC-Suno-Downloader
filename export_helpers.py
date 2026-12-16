import os,json,re,time,shutil,unicodedata,zipfile
from pathlib import Path

def file_key(name):
    """Compare a track title with a downloaded filename stem.
    Suno/Toolkit replace characters such as ':' with a space, while safe() uses '_'
    (e.g. "Crossroads at 4:04" vs "Crossroads at 4 04" vs "Crossroads at 4_04")."""
    n=unicodedata.normalize('NFC',name)
    n=re.sub(r'[\\/:*?"<>|_\x00-\x1f]',' ',n)
    return re.sub(r'\s+',' ',n).strip(' .').casefold()

def download_folder(s):
    p=Path(os.environ.get('CC_BRAVE_PREFERENCES',str(Path.home()/'Library/Application Support/BraveSoftware/Brave-Browser/Default/Preferences'))).expanduser()
    d=Path(json.loads(p.read_text()).get('download',{}).get('default_directory','')).resolve()
    if not d.is_dir() or not d.is_relative_to(s.BASE.resolve()): raise ValueError('Set Brave downloads inside the shared Suno folder.')
    return d

def snapshot(d,ext):
    return {p.name:(p.stat().st_mtime_ns,p.stat().st_size) for p in d.glob('*'+ext) if p.is_file()}

def tab_open(s,url):
    return s.run_as('''on run argv
tell application "Brave Browser"
set t to make new tab at end of tabs of front window with properties {URL:(item 1 of argv)}
return id of t
end tell
end run''',url)

def tab_cmd(s,tid,value,action='js'):
    return s.run_as('''on run argv
tell application "Brave Browser"
repeat with w in windows
repeat with t in tabs of w
if (id of t as text) is (item 1 of argv) then
if (item 3 of argv) is "nav" then
set URL of t to item 2 of argv
return "OK"
else if (item 3 of argv) is "close" then
close t
return "OK"
else
return execute t javascript (item 2 of argv)
end if
end if
end repeat
end repeat
error "Export tab unavailable"
end tell
end run''',str(tid),value,action)

def lrc_ok(s,p,t):
    if not s.valid_lrc(p):return False
    stamps=[int(a)*60+float(b) for a,b in re.findall(r'^\[(\d+):(\d+(?:\.\d+)?)\]',p.read_text(encoding='utf-8-sig'),re.M)]
    return not t.get('duration') or stamps[-1]<=t['duration']+2

def poll(f,seconds=30):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            v=f()
            if v:return v
        except Exception:pass
        time.sleep(.5)
    return None

def lyrics_export(s,data):
    d=download_folder(s);dest=s.folder(data);missing=[]
    pending=[t for t in data['tracks'] if not lrc_ok(s,dest/(s.safe(t['title'])+' ['+t['id'][:8]+'].lrc'),t)]
    if not pending:return []
    tid=tab_open(s,'https://suno.com/song/'+pending[0]['id'])
    try:
        for i,t in enumerate(pending):
            dst=dest/(s.safe(t['title'])+' ['+t['id'][:8]+'].lrc')
            if dst.exists():missing.append(t['title']+': existing LRC invalid');continue
            try:
                if i:tab_cmd(s,tid,'https://suno.com/song/'+t['id'],'nav')
                q='''(()=>{if(location.pathname!=="/song/"+'''+json.dumps(t['id'])+''')return "WAIT";let b=document.querySelector("[data-spm-song-download-host]")?.shadowRoot?.querySelector("button[aria-label='Download lyrics']");if(!b)return "WAIT";b.click();return "OPEN"})()'''
                if not poll(lambda:tab_cmd(s,tid,q)=='OPEN',25):raise ValueError('lyrics control unavailable')
                before=snapshot(d,'.lrc')
                q=r'''(()=>{let b=[...(document.querySelector("#suno-prompt-manager-host")?.shadowRoot?.querySelectorAll("button")||[])].find(e=>e.innerText.trim().startsWith("LRC\n")&&!e.disabled);if(!b)return "WAIT";b.click();return "CLICKED"})()'''
                if not poll(lambda:tab_cmd(s,tid,q)=='CLICKED',25):raise ValueError('timed lyrics unavailable')
                def find():
                    out=[]
                    for name,state in snapshot(d,'.lrc').items():
                        if before.get(name)==state:continue
                        f=d/name;n=unicodedata.normalize('NFC',f.stem)
                        if file_key(re.sub(r' \(\d+\)$','',n))==file_key(t['title']) or file_key(n)==file_key(t['title']):
                            if lrc_ok(s,f,t):out.append(f)
                    return out[0] if len(out)==1 else None
                src=poll(find,15)
                if not src:raise ValueError('export file not verified')
                with src.open('rb') as a,dst.open('xb') as b:shutil.copyfileobj(a,b)
                print('LRC OK',t['id'],t['title'],flush=True)
            except Exception as e:
                missing.append(t['title']+': '+str(e));print('LRC MISSING',missing[-1],flush=True)
    finally:
        try:tab_cmd(s,tid,'','close')
        except Exception:pass
    return missing

def wav_export(s,data):
    if all(t['wav'] for t in s.status(data)):return
    d=download_folder(s);before=snapshot(d,'.zip')
    selection=json.loads(s.prepare(data))
    if 'WAV' not in selection['format']:raise ValueError('WAV format not selected')
    s.browser('document.querySelector("#lib-download-selected").click(); "Started"')
    def find():
        for name,state in snapshot(d,'.zip').items():
            if not name.startswith('Suno Library') or before.get(name)==state:continue
            f=d/name
            try:
                with zipfile.ZipFile(f) as z:
                    if sum(x.filename.lower().endswith('.wav') for x in z.infolist())>=selection['selected']:return f
            except Exception:pass
        return None
    archive=poll(find,900)
    if archive:s.import_zip(data,archive)
    else:raise ValueError('Toolkit archive not verified; use Import WAV archive if it completes later.')

