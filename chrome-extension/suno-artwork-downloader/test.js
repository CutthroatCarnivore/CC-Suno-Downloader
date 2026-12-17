"use strict";
const assert=require("node:assert/strict");
const {artworkURL,bestSource,srcsetSources,underscoreName,filename,largeVariant,isCover,pickDownload}=require("./core.js");
const fs=require("node:fs"),vm=require("node:vm");
const id="12345678-1234-4123-8123-123456789abc",url="https://cdn2.suno.ai/image_"+id+".jpeg",large="https://cdn2.suno.ai/image_large_"+id+".jpeg";
(async()=>{
const checks=[
["valid CDN",artworkURL(url),url],
["proxy unwrap",artworkURL("https://suno.com/_next/image?url="+encodeURIComponent(url)+"&w=128"),url],
["foreign proxy rejected",artworkURL("https://suno.com/_next/image?url=https%3A%2F%2Fevil.test%2Fx.png"),null],
["spoofed CDN rejected",artworkURL("https://cdn2.suno.ai.evil.test/x.png"),null],
["audio rejected",artworkURL("https://cdn1.suno.ai/x.mp3"),null],
["insecure rejected",artworkURL(url.replace("https:","http:")),null],
["credentials rejected",artworkURL(url.replace("https://","https://a@")),null],
["data rejected",artworkURL("data:image/png;base64,AA"),null],
["source selection",bestSource([{url,score:64},{url:large,score:512}]),large],
["srcset width",srcsetSources(url+" 128w, "+large+" 512w")[1].score,512],
["filename",filename("../My: Song?",url),"Suno Artwork/My_Song.jpeg"],
["version filename",filename("Out of Air (Version 2)",url),"Suno Artwork/Out_of_Air_Version_2.jpeg"],
["apostrophes dropped",underscoreName("Cruisin' Highway 101 (Version 1)"),"Cruisin_Highway_101_Version_1"],
["curly apostrophe",underscoreName("I\u2019m an Industry Plant (Version 12)"),"Im_an_Industry_Plant_Version_12"],
["decimal version kept",underscoreName("Respawn v4.5 Remix"),"Respawn_v4.5_Remix"],
["emoji and dashes",underscoreName("\ud83d\ude08 Haters Anonymous \u2014 Version 3."),"Haters_Anonymous_Version_3"],
["empty title",underscoreName("  "),"Suno_artwork"],
["reserved filename",filename("CON","https://cdn2.suno.ai/cover.webp"),"Suno Artwork/Suno_CON.webp"],
["larger variant",largeVariant(url),large],
["signed source retained",largeVariant(url+"?token=x"),null],
["song art",isCover({url,width:48,height:48}),true],
["playlist cover",isCover({url:"https://cdn2.suno.ai/collection.png",width:180,height:180,context:true}),true],
["album cover",isCover({url:"https://cdn2.suno.ai/cover.webp",width:200,height:200,description:"Album cover"}),true],
["avatar excluded",isCover({url,width:48,height:48,description:"profile picture",context:true}),false],
["small icon excluded",isCover({url,width:20,height:20,context:true}),false],
["large verified",await pickDownload(url,async()=>({ok:true,headers:{get:()=>"image/jpeg"}})),large],
["large unavailable fallback",await pickDownload(url,async()=>({ok:false,headers:{get:()=>"text/html"}})),url],
["network failure fallback",await pickDownload(url,async()=>{throw new Error("offline")}),url],
["wrong MIME fallback",await pickDownload(url,async()=>({ok:true,headers:{get:()=>"text/html"}})),url]
];
for(const [name,actual,expected] of checks)assert.equal(actual,expected,name);
const manifest=JSON.parse(fs.readFileSync(__dirname+"/manifest.json","utf8"));
assert.equal(manifest.manifest_version,3);
assert.deepEqual(manifest.permissions,["downloads"]);
for(const name of [...manifest.content_scripts[0].js,manifest.background.service_worker])new vm.Script(fs.readFileSync(__dirname+"/"+name,"utf8"),{filename:name});
let handler,request;
const context=vm.createContext({URL,AbortSignal,fetch:async()=>({ok:true,headers:{get:()=>"image/jpeg"}}),chrome:{runtime:{onMessage:{addListener:f=>handler=f}},downloads:{download:async opts=>{request=opts;return 7;}}}});
context.importScripts=()=>vm.runInContext(fs.readFileSync(__dirname+"/core.js","utf8"),context);
vm.runInContext(fs.readFileSync(__dirname+"/background.js","utf8"),context);
const send=(message,sender)=>new Promise(resolve=>{assert.equal(handler(message,sender,resolve),true);});
const result=await send({type:"cc-suno-artwork-download",url,title:"My Song"},{url:"https://suno.com/song/"+id});
assert.equal(result.ok,true);assert.equal(result.id,7);
assert.equal(request.url,large);assert.equal(request.conflictAction,"uniquify");
assert.equal(request.filename,"Suno Artwork/My_Song.jpeg");
assert.equal((await send({type:"cc-suno-artwork-download",url},{url:"https://evil.test/"})).ok,false);
assert.equal((await send({type:"cc-suno-artwork-download",url:"https://evil.test/x.png"},{url:"https://suno.com/"})).ok,false);
console.log(checks.length+" artwork checks + 7 download-handler assertions passed; manifest and script syntax validated.");
})().catch(e=>{console.error(e);process.exitCode=1;});
