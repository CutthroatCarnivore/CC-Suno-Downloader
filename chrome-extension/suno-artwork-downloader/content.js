"use strict";
(() => {
  if(document.getElementById("cc-suno-artwork-overlay"))return;
  const host=document.createElement("div");
  host.id="cc-suno-artwork-overlay";
  host.style.cssText="position:fixed!important;inset:0!important;z-index:2147483646!important;pointer-events:none!important;";
  const shadow=host.attachShadow({mode:"open"});
  const style=document.createElement("style");
  style.textContent="button{position:absolute;pointer-events:auto;display:grid;place-items:center;width:25px;height:25px;padding:0;border:1px solid #ffffff80;border-radius:7px;background:#151515e8;color:#fff;box-shadow:0 1px 5px #0008;cursor:pointer;font:17px system-ui;line-height:1}button:hover,button:focus-visible{background:#fff;color:#111;outline:2px solid #ac74ff;outline-offset:1px}button:disabled{cursor:wait;opacity:.7}.notice{position:absolute;bottom:20px;right:20px;max-width:320px;padding:10px 14px;background:#181818;color:white;border-radius:8px;font:13px system-ui;box-shadow:0 2px 12px #0009}";
  shadow.append(style);
  (document.body||document.documentElement).append(host);
  const buttons=new Map();
  let pending=false,noticeTimer;
  const selector='img,video[poster],[role="img"],[style*="background-image"]';
  const linkSelector='a[href*="/song/"],a[href*="/playlist/"],a[href*="/album/"]';
  function details(el,rect) {
    const src=[];
    if(el instanceof HTMLImageElement) {
      src.push({url:el.currentSrc||el.src,score:el.naturalWidth||rect.width},{url:el.src,score:rect.width});
      src.push(...SunoArt.srcsetSources(el.getAttribute("srcset"),rect.width));
      for(const source of el.closest("picture")?.querySelectorAll("source")||[]) {
        if(!source.media||matchMedia(source.media).matches)src.push(...SunoArt.srcsetSources(source.getAttribute("srcset"),rect.width));
      }
    } else if(el instanceof HTMLVideoElement) {
      src.push({url:el.poster,score:rect.width});
    } else {
      const background=getComputedStyle(el).backgroundImage;
      for(const match of background.matchAll(/url\(["']?([^"')]+)["']?\)/g))src.push({url:match[1],score:rect.width});
    }
    const url=SunoArt.bestSource(src);
    if(!url)return null;
    const link=el.closest(linkSelector);
    const row=el.closest('[role="row"],[role="listitem"],article,li');
    const nearby=link||row||el.parentElement?.parentElement;
    const nearbyLink=nearby?.querySelector(linkSelector);
    const page=/^\/(song|playlist|album)\//.test(location.pathname);
    const description=[el.getAttribute("alt"),el.getAttribute("aria-label"),el.getAttribute("title"),el.getAttribute("class"),el.parentElement?.getAttribute("class")].filter(Boolean).join(" ");
    if(!SunoArt.isCover({url,width:rect.width,height:rect.height,description,context:Boolean(link||nearbyLink||page)}))return null;
    if(el.closest('a[href^="/@"]')&&!link&&!nearbyLink)return null;
    const labels=[link?.getAttribute("aria-label"),nearbyLink?.getAttribute("aria-label"),nearbyLink?.textContent,link?.textContent,el.getAttribute("alt"),el.getAttribute("title"),nearby?.querySelector('h1,h2,h3,[data-testid*="title"]')?.textContent,page?document.querySelector("h1")?.textContent:null];
    const title=labels.map(x=>String(x||"").replace(/\s+/g," ").trim()).find(x=>x&&x.length<=150&&!/^(?:cover(?: art)?|artwork|image|album(?: art)?|song|playlist|play|thumbnail)$/i.test(x))||"Suno artwork";
    return {url,title};
  }
  function toast(message) {
    shadow.querySelector(".notice")?.remove();
    const n=document.createElement("div");n.className="notice";n.setAttribute("role","status");n.textContent=message;shadow.append(n);
    clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>n.remove(),3500);
  }
  function makeButton(el) {
    const b=document.createElement("button");b.type="button";b.textContent="↓";
    for(const name of ["pointerdown","mousedown","dblclick"])b.addEventListener(name,e=>e.stopPropagation());
    b.addEventListener("click",async e=>{
      e.preventDefault();e.stopPropagation();
      if(b.disabled)return;
      const data=details(el,el.getBoundingClientRect());if(!data)return;
      b.disabled=true;b.textContent="…";
      try{
        const result=await chrome.runtime.sendMessage({type:"cc-suno-artwork-download",...data});
        if(!result?.ok)throw new Error(result?.error||"No response from extension");
        b.textContent="✓";toast("Artwork download started");
      }catch(error){b.textContent="!";toast("Download could not start: "+error.message);}
      finally{setTimeout(()=>{b.disabled=false;b.textContent="↓";},1100);}
    });
    shadow.append(b);return b;
  }
  function refresh() {
    pending=false;
    if(!host.isConnected)(document.body||document.documentElement).append(host);
    const keep=new Set(),seen=new Set();
    for(const el of document.querySelectorAll(selector)) {
      const r=el.getBoundingClientRect();
      if(r.width<32||r.height<32||r.bottom<=0||r.right<=0||r.top>=innerHeight||r.left>=innerWidth)continue;
      if(getComputedStyle(el).visibility!=="visible")continue;
      const x=Math.max(2,Math.min(innerWidth-27,r.right-27)),y=Math.max(2,r.top+2);
      if(y+25>Math.min(r.bottom,innerHeight))continue;
      const hit=document.elementFromPoint(x+12,y+12);
      if(hit&&hit!==host&&!el.contains(hit)&&!hit.contains(el)&&!el.parentElement?.contains(hit))continue;
      const data=details(el,r);if(!data)continue;
      const key=[Math.round(x/5),Math.round(y/5),data.url].join("|");
      if(seen.has(key))continue;seen.add(key);keep.add(el);
      let b=buttons.get(el);if(!b){b=makeButton(el);buttons.set(el,b);}
      b.style.left=x+"px";b.style.top=y+"px";
      b.setAttribute("aria-label","Download artwork: "+data.title);
      b.title="Download artwork: "+data.title;
    }
    for(const [el,b] of buttons)if(!keep.has(el)){b.remove();buttons.delete(el);}
  }
  function schedule(){if(!pending){pending=true;requestAnimationFrame(refresh);}}
  const observer=new MutationObserver(records=>{
    if(records.some(r=>r.target!==host&&!host.contains(r.target)))schedule();
  });
  observer.observe(document.documentElement,{subtree:true,childList:true,attributes:true,attributeFilter:["src","srcset","poster","style","class","href","alt","aria-label"]});
  window.addEventListener("scroll",schedule,{capture:true,passive:true});
  window.addEventListener("resize",schedule,{passive:true});
  window.addEventListener("popstate",schedule);
  document.addEventListener("load",schedule,true);
  schedule();
})();
