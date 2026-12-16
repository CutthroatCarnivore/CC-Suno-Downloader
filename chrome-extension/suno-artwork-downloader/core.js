"use strict";
function artworkURL(raw, base="https://suno.com/") {
  try {
    const u=new URL(raw,base);
    if(u.protocol!=="https:"||u.username||u.password||u.port) return null;
    if(["suno.com","www.suno.com"].includes(u.hostname)&&u.pathname==="/_next/image") {
      const inner=u.searchParams.get("url");
      if(!inner) return null;
      const v=new URL(inner,u.origin);
      if(v.pathname==="/_next/image") return null;
      return artworkURL(v.href,base);
    }
    if(!/^(?:cdn[0-9]*|images|media)\.suno\.(?:ai|com)$/.test(u.hostname)) return null;
    if(!/\.(?:jpe?g|png|webp|avif|gif)$/i.test(u.pathname)) return null;
    u.hash="";
    return u.href;
  } catch { return null; }
}
function bestSource(sources) {
  const valid=sources.map(x=>({url:artworkURL(x.url),score:Number(x.score)||0})).filter(x=>x.url);
  valid.sort((a,b)=>b.score-a.score||Number(/\/image_large_/.test(b.url))-Number(/\/image_large_/.test(a.url)));
  return valid[0]?.url||null;
}
function srcsetSources(set,width=100) {
  return String(set||"").split(",").map(part=>{
    const [url,descriptor="1x"]=part.trim().split(/\s+/);
    const n=parseFloat(descriptor);
    return {url,score:descriptor.endsWith("w")?n:descriptor.endsWith("x")?n*width:0};
  }).filter(x=>x.url&&Number.isFinite(x.score));
}
function cleanName(value) {
  return String(value||"").normalize("NFKC").replace(/[\u0000-\u001f\u007f-\u009f<>:"/\\|?*\u202a-\u202e\u2066-\u2069]/g," ").replace(/\s+/g," ").trim().replace(/^[.\s]+|[.\s]+$/g,"").slice(0,100).trim()||"Suno artwork";
}
function filename(title,url) {
  const path=new URL(url).pathname;
  const id=path.match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i)?.[0].slice(0,8);
  const ext=path.match(/\.(jpe?g|png|webp|avif|gif)$/i)?.[1].toLowerCase()||"jpg";
  let name=cleanName(title);
  if(/^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(name)) name="Suno "+name;
  return "Suno Artwork/"+name+(id?" ["+id+"]":"")+"."+ext;
}
function largeVariant(url) {
  const u=new URL(url);
  if(u.search||!/^\/image_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(?:jpe?g|png|webp)$/i.test(u.pathname)) return null;
  u.pathname=u.pathname.replace("/image_","/image_large_");
  return u.href;
}
function isCover({url,width,height,description="",context=false}) {
  if(!url||width<32||height<32||width/height<0.55||width/height>1.8) return false;
  if(/\b(?:avatar|profile picture|profile photo|user photo|emoji|logo|icon|badge)\b/i.test(description)) return false;
  return context||/\/image_(?:large_)?[0-9a-f-]{36}\./i.test(url)||/\b(?:album|playlist|song|track|cover|artwork)\b/i.test(description);
}
async function pickDownload(url, fetcher) {
  const candidate=largeVariant(url);
  if(candidate) {
    try {
      const response=await fetcher(candidate,{method:"HEAD",credentials:"omit",redirect:"error",signal:AbortSignal.timeout(3500)});
      const mime=response.headers.get("content-type")||"";
      const ext=new URL(candidate).pathname.split(".").pop().toLowerCase();
      if(response.ok&&mime.split(";")[0].trim().toLowerCase()==="image/"+(ext==="jpg"?"jpeg":ext)) return candidate;
    } catch {}
  }
  return url;
}
const SunoArt={artworkURL,bestSource,srcsetSources,cleanName,filename,largeVariant,isCover,pickDownload};
if(typeof module!=="undefined"&&module.exports)module.exports=SunoArt;
