"""Vocal-specific chorus diagnostic using cached HTDemucs and Whisper.cpp. No external uploads."""
import os,sys,json,math,re,subprocess,difflib,statistics
from pathlib import Path
import numpy as np
ROOT=Path(os.environ.get('CC_AUDIO_MODELS',str(Path(__file__).resolve().parent/'models'))).expanduser()
os.environ.setdefault('TORCH_HOME',str(ROOT/'torch-home'))
os.environ.setdefault('PYTORCH_ENABLE_MPS_FALLBACK','1')
import torch
from demucs.pretrained import get_model
from demucs.apply import apply_model
FF='ffmpeg'
def decode(path,a,b):
 r=subprocess.run([FF,'-nostdin','-v','error','-ss',str(max(0,a)),'-i',str(path),'-t',str(b-a),'-ac','2','-ar','44100','-f','f32le','pipe:1'],capture_output=True,check=True,timeout=60)
 return np.frombuffer(r.stdout,dtype='<f4').copy().reshape(-1,2).T
def pitch_stats(x,sr):
 # autocorrelation-based periodicity on separated vocals. Only sustained voiced frames.
 x=x[::3];sr=sr/3;size=1024;hop=256
 if len(x)<size:return {}
 frames=np.lib.stride_tricks.sliding_window_view(x,size)[::hop].copy()
 rms=np.sqrt(np.mean(frames**2,axis=1));threshold=max(.002,float(np.percentile(rms,70))*.15)
 frames=(frames-frames.mean(axis=1,keepdims=True))*np.hanning(size)
 fft=np.fft.rfft(frames,n=2048,axis=1); ac=np.fft.irfft(abs(fft)**2,axis=1)[:,:size];ac/=np.maximum(ac[:,:1],1e-10)
 lo=int(sr/650);hi=int(sr/75)
 f0=[];strength=[]
 for j in range(len(ac)):
  if rms[j]<threshold: f0.append(None);continue
  a=ac[j]; peaks=[k for k in range(lo+1,hi-1) if a[k]>a[k-1] and a[k]>=a[k+1]]
  if not peaks:f0.append(None);continue
  top=max(a[k] for k in peaks)
  if top<.62:f0.append(None);continue
  k=next(k for k in peaks if a[k]>=.9*top); f0.append(float(sr/k));strength.append(float(a[k]))
 cents=[1200*math.log2(v/u) for u,v in zip(f0,f0[1:]) if u and v and abs(1200*math.log2(v/u))<200]
 return {'voiced_fraction':round(sum(v is not None for v in f0)/len(f0),3),'median_f0_hz':round(statistics.median(v for v in f0 if v),2) if any(f0) else None,'median_periodicity':round(statistics.median(strength),3) if strength else None,'median_adjacent_pitch_change_cents':round(statistics.median(abs(c) for c in cents),2) if cents else None}
def main(folder,limit=None):
 import wave
 torch.set_num_threads(2)
 model=get_model('htdemucs')
 model.eval()
 device='cpu'  # same verified separation path; MPS failed on HTDemucs here
 data=json.loads((folder/'chorus_dance_report.json').read_text())
 cache=folder/'chorus_vocal_diagnostics.json'
 try:out=json.loads(cache.read_text())
 except Exception:out={'method':'HTDemucs separated vocals, first aligned chorus only. Autocorrelation pitch periodicity and Whisper.cpp transcription agreement are diagnostics, not a singing quality, emotional delivery or singer-identity score. Rap, vibrato, harmonies and ASR errors can affect measurements.','tracks':{}}
 work=folder/'Chorus Review';work.mkdir(exist_ok=True)
 for i,t in enumerate(data['tracks'][:limit] if limit else data['tracks'],1):
  id=t['id']
  if not t.get('choruses'):continue
  if id in out['tracks'] and 'pitch' in out['tracks'][id]:continue
  try:
   src=next(p for p in folder.glob('*.wav') if p.name.endswith(' ['+id[:8]+'].wav'))
   sec=t['choruses'][0];x=decode(src,sec['start'],sec['end'])
   mix=torch.from_numpy(x).float()
   with torch.inference_mode():
    ref=mix.mean(0); mu=ref.mean(); sd=ref.std().clamp(min=1e-6)
    try:stems=apply_model(model,((mix-mu)/sd)[None],device=device,shifts=0,split=True,overlap=.25,progress=False,num_workers=0)[0].cpu()*sd+mu
    except Exception as e:
     if device!='mps':raise
     print('MPS separation failed; CPU retry:',str(e)[:120],flush=True);device='cpu';stems=apply_model(model,((mix-mu)/sd)[None],device=device,shifts=0,split=True,overlap=.25,progress=False,num_workers=0)[0].cpu()*sd+mu
   v=stems[model.sources.index('vocals')].numpy().mean(axis=0)
   name=id+'.wav';dest=work/name
   with wave.open(str(dest),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(44100);w.writeframes(np.clip(v*32767,-32768,32767).astype('<i2').tobytes())
   # Whisper expects mono 16k PCM WAV; score independent transcript against timed chorus words.
   p16=work/(id+'-16k.wav');subprocess.run([FF,'-nostdin','-v','error','-y','-i',str(dest),'-ar','16000','-ac','1',str(p16)],check=True,timeout=30)
   prefix=work/(id+'-asr');r=subprocess.run(['whisper-cli','-m',str(ROOT/'whisper/ggml-small.en.bin'),'-f',str(p16),'-l','en','-t','2','-oj','-of',str(prefix)],capture_output=True,text=True,timeout=180)
   asr=None;agreement=None
   if r.returncode==0 and prefix.with_suffix('.json').exists():
    a=json.loads(prefix.with_suffix('.json').read_text());asr=' '.join(x['text'] for x in a.get('transcription',[]))
    expected=[]
    for line in src.with_suffix('.lrc').read_text(encoding='utf-8-sig').splitlines():
     m=re.match(r'^\[(\d+):(\d+(?:\.\d+)?)\](.*)$',line)
     if m and sec['start']-.03<=int(m[1])*60+float(m[2])<sec['end']:expected.append(m[3])
    def tok(s):return re.findall(r"[\w']+",s.lower().replace('’',"'"))
    if tok(' '.join(expected)) and tok(asr):agreement=round(difflib.SequenceMatcher(None,tok(' '.join(expected)),tok(asr),autojunk=False).ratio(),3)
   out['tracks'][id]={'title':t['title'],'section':sec,'pitch':pitch_stats(v,44100),'asr_text_agreement':agreement,'separation_device':device,'vocal_stem':str(dest),'asr_available':asr is not None}
   print(i,t['title'],out['tracks'][id],flush=True)
  except Exception as e:out['tracks'][id]={'title':t['title'],'error':str(e)[:350]};print('ERROR',t['title'],str(e)[:350],flush=True)
  cache.write_text(json.dumps(out,indent=2,ensure_ascii=False))
if __name__=='__main__':main(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else None)

