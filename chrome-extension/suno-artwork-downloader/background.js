"use strict";
importScripts("core.js");
chrome.runtime.onMessage.addListener((message,sender,reply)=>{
  if(message?.type!=="cc-suno-artwork-download")return false;
  (async()=>{
    try{
      const origin=new URL(sender.url||"");
      if(origin.protocol!=="https:"||!["suno.com","www.suno.com"].includes(origin.hostname))throw new Error("Unsupported page");
      const url=SunoArt.artworkURL(message.url);
      if(!url)throw new Error("Unsupported artwork URL");
      const chosen=await SunoArt.pickDownload(url,fetch);
      const id=await chrome.downloads.download({url:chosen,filename:SunoArt.filename(message.title,chosen),conflictAction:"uniquify",saveAs:false});
      reply({ok:true,id});
    }catch(error){reply({ok:false,error:String(error.message||error)});}
  })();
  return true;
});
