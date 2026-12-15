"""Optional full-song MuseCritic worker for a separately provisioned CUDA machine.
Requires the upstream repository and weights on a locally mounted drive.
No network calls, upload, or automatic installation."""
import argparse, importlib.util, json, math, sys
from pathlib import Path
from analyze import digest, source_file, write_json

KEYS=('Coherence','Musicality','Memorability','Clarity','Naturalness')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--device',default='cuda:0');p.add_argument('--limit',type=int)
    a=p.parse_args();folder=a.folder.resolve();repo=a.repo.resolve();modelpath=a.model.resolve()
    import torch
    if not a.device.startswith('cuda') or not torch.cuda.is_available():raise RuntimeError('Use a compatible CUDA machine; the unquantized model is too large for the 16 GB Mac.')
    manifest=json.loads((folder/'cc_export_manifest.json').read_text())
    spec=importlib.util.spec_from_file_location('cc_musecritic_infer',repo/'infer'/'infer.py')
    infer=importlib.util.module_from_spec(spec);spec.loader.exec_module(infer)
    infer.INFER_CODE_PATH=repo/'infer'
    example=json.loads((repo/'infer'/'examples'/'input.jsonl').read_text().splitlines()[0])
    prompt=next(m['content'] for m in example['messages'] if m['role']=='user')
    # Preserve the upstream evaluation rubric and language to avoid unvalidated prompt changes.
    device=torch.device(a.device)
    _,_,Processor=infer.load_components(modelpath)
    processor=Processor.from_pretrained(str(modelpath),local_files_only=True,enable_time_marker=False)
    model=infer.load_model(modelpath,device)
    cachefile=folder/'musecritic_audio_cache.json'
    try:cache=json.loads(cachefile.read_text())
    except Exception:cache={'tracks':{}}
    model_id=str(modelpath)+'|'+digest(modelpath/'config.json')
    if cache.get('model')!=model_id:cache={'model':model_id,'tracks':{}}
    for t in manifest['tracks'][:a.limit] if a.limit else manifest['tracks']:
        try:
            wav=source_file(folder,t);sha=digest(wav);old=cache['tracks'].get(t['id'],{})
            if old.get('sha256')==sha and 'scores' in old:continue
            r=infer.infer_one(model,processor,{'messages':[{'role':'user','content':prompt}],'audios':[str(wav)]},device,4096)
            scores=r['model_infer']
            if not all(k in scores and math.isfinite(scores[k]) and 1<=scores[k]<=5 for k in KEYS):raise ValueError('Invalid model scores')
            cache['tracks'][t['id']]={'sha256':sha,'title':t['title'],'scores':scores,'critique':r['infer_critic']}
            write_json(cachefile,cache);print(t['title'],scores,flush=True)
        except Exception as e:print('FAILED',t['title'],e,file=sys.stderr,flush=True)
    print('Saved',cachefile,flush=True)
if __name__=='__main__':main()

