#!/usr/bin/env node
// Local audio classification with an explicitly verified, preinstalled model.
// Similarities are comparative model suggestions, not calibrated probabilities.
import { readFileSync, realpathSync, lstatSync, writeFileSync, renameSync, mkdirSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { dirname, join, resolve, relative, isAbsolute, sep, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
const here=dirname(fileURLToPath(import.meta.url));
const sha=p=>createHash('sha256').update(readFileSync(p)).digest('hex');
const read=p=>JSON.parse(readFileSync(p,'utf8'));
const categories={
  genre:['happy hardcore dance music','Eurobeat dance music','uplifting trance','big room electronic dance music','chiptune music','pop punk music','nu metal and rap rock','hip hop music','acoustic pop music','other music'],
  mood:['energetic uplifting music','aggressive tense music','romantic tender music','dark melancholic music','playful cheerful music','calm relaxed music'],
  instrumentation:['distorted electric guitar','acoustic guitar','piano','synthesizer lead','synthesizer bass','electronic dance kick drums','acoustic rock drum kit','orchestral strings'],
  vocals:['male singing','female singing','rap vocals','screamed vocals','instrumental music']
};
function save(p,obj){mkdirSync(dirname(p),{recursive:true,mode:0o700});const tmp=p+'.tmp-'+process.pid;writeFileSync(tmp,JSON.stringify(obj,null,2)+'\n',{mode:0o600,flag:'wx'});renameSync(tmp,p);}
function scoped(root,rel){
  if(typeof rel!=='string'||isAbsolute(rel)||rel.split(/[\\/]/).includes('..')||rel.includes('://'))throw Error('Relative local audio only');
  const r=realpathSync(root),p=resolve(r,rel),delta=relative(r,p);
  if(!delta||delta.startsWith('..'+sep)||isAbsolute(delta))throw Error('Outside root');
  let q=r;for(const x of delta.split(sep)){q=join(q,x);if(lstatSync(q).isSymbolicLink())throw Error('Symlink rejected');}
  if(!lstatSync(p).isFile()||!['.mp3','.wav','.flac','.m4a','.ogg','.opus','.aiff'].includes(extname(p).toLowerCase()))throw Error('Invalid audio');
  return p;
}
async function main(){
  const [root,rosterPath,out,limitRaw='3']=process.argv.slice(2),limit=Number(limitRaw);
  if(!root||!rosterPath||!out||!Number.isInteger(limit)||limit<1||limit>100)throw Error('Usage: node clap_semantic.mjs LOCAL_ROOT ROSTER_JSON OUTPUT_JSON [MAX_TRACKS]');
  const receipt=read(join(here,'model-receipt.json'));
  if(receipt.model!=='Xenova/clap-htsat-unfused'||receipt.revision!=='c28f2883575e590e04d3146ff0713c2448d691ba')throw Error('Unqualified model revision');
  const modelDir=join(here,'models',receipt.model);
  const expected=['config.json','preprocessor_config.json','tokenizer.json','tokenizer_config.json','special_tokens_map.json','merges.txt','vocab.json','README.md','onnx/model_quantized.onnx'];
  if(Object.keys(receipt.files).length!==expected.length||expected.some(n=>typeof receipt.files[n]!=='string'||sha(join(modelDir,n))!==receipt.files[n]))throw Error('Model checksum mismatch');
  const {pipeline,env}=await import('@huggingface/transformers');
  env.allowRemoteModels=false;env.allowLocalModels=true;env.localModelPath=join(here,'models')+sep;
  const classifier=await pipeline('zero-shot-audio-classification',receipt.model,{dtype:'q8',device:'cpu',local_files_only:true,session_options:{intraOpNumThreads:2,interOpNumThreads:1}});
  const labels=Object.values(categories).flat(),roster=read(rosterPath),rows=[],seen=new Set();
  const identity={model:receipt.model,revision:receipt.revision,model_receipt_sha256:sha(join(here,'model-receipt.json')),wrapper_sha256:sha(fileURLToPath(import.meta.url)),runtime:env.version,label_groups:categories,window_policy:'3x10s at 18/50/82 percent'};
  const cacheDir=out+'.cache';mkdirSync(cacheDir,{recursive:true,mode:0o700});
  let hits=0,computed=0;
  const startWall=Date.now();
  function checkpoint(){save(out,{schema:1,scope:'local sampled zero-shot model ranking; not verified genre, mood or instrument presence; no AI provider upload',...identity,rows,cache_hits:hits,computed,wall_seconds:(Date.now()-startWall)/1000});}
  for(const item of roster.tracks){
    if(seen.has(item.id))continue;seen.add(item.id);if(rows.length>=limit)break;
    try{
      const p=scoped(root,item.file),h=sha(p);
      const key=createHash('sha256').update(JSON.stringify({audio:h,identity})).digest('hex');
      const cache=join(cacheDir,key+'.json');
      if(existsSync(cache)){
        const d=read(cache);
        if(JSON.stringify(d.identity)!==JSON.stringify(identity)||d.source_sha256!==h)throw Error('Cache mismatch');
        rows.push({...d.row,id:item.id,title:item.title});hits++;checkpoint();continue;
      }
      const duration=Number(execFileSync('ffprobe',['-v','error','-protocol_whitelist','file,pipe','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',p],{encoding:'utf8',timeout:15000}));
      if(!Number.isFinite(duration)||duration<10)throw Error('Short or invalid audio');
      const starts=[.18,.5,.82].map(x=>Math.max(0,Math.min(duration-10,x*duration-5))), windows=[];
      for(const start of starts){
        const b=execFileSync('ffmpeg',['-nostdin','-v','error','-protocol_whitelist','file,pipe','-threads','1','-ss',String(start),'-i',p,'-t','10','-vn','-ac','1','-ar','48000','-f','f32le','pipe:1'],{timeout:30000,maxBuffer:4*1024*1024});
        const pcm=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));
        if(pcm.length<48000*8||!pcm.every(Number.isFinite)||!pcm.some(x=>Math.abs(x)>1e-5))throw Error('Silent or invalid sample');
        const a=await classifier(pcm,labels,{hypothesis_template:'This music contains {}.'});
        if(a.length!==labels.length||a.some(x=>!Number.isFinite(x.score)))throw Error('Invalid model scores');
        windows.push({start_seconds:start,scores:a});
      }
      const summaries={};
      for(const [name,options] of Object.entries(categories)){
        const scores=options.map(label=>({label,mean_relative_score:windows.reduce((sum,w)=>sum+w.scores.find(x=>x.label===label).score,0)/windows.length})).sort((a,b)=>b.mean_relative_score-a.mean_relative_score);
        summaries[name]=scores.slice(0,3);
      }
      if(sha(p)!==h)throw Error('Audio changed');
      const row={id:item.id,title:item.title,source_sha256:h,status:'measured',windows,suggestions:summaries};
      save(cache,{identity,source_sha256:h,row});rows.push(row);computed++;
      console.log(JSON.stringify({id:item.id,status:'measured',suggestions:Object.fromEntries(Object.entries(summaries).map(([k,v])=>[k,v[0].label]))}));
    }catch(e){rows.push({id:item.id,status:'unavailable',reason:e.message});console.error('Track held:',e.message);}
    checkpoint();
  }
  await classifier.dispose();
  if(!rows.some(r=>r.status==='measured'))process.exitCode=2;
}
await main();
