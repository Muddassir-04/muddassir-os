const el=id=>document.getElementById(id);
let pending=[],source;
const status=s=>{el("status").textContent=s};
function reset(){
 pending=[];source=null;el("save").disabled=true;
}
async function current(){
 if(!el("confirm").checked)throw Error("Confirm personal use first.");
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 if(!tab?.url || !Object.hasOwn(providers,new URL(tab.url).origin))throw Error("Open a supported personal chat.");
 return tab;
}
el("confirm").onchange=reset;
el("review").onclick=async()=>{
 reset();
 try{
  const tab=await current();
  const [frame]=await chrome.scripting.executeScript({target:{tabId:tab.id},files:["topics.js","scan.js"]});
  const origin=new URL(tab.url).origin;
  const rows=(frame.result||[]).map(r=>({...r,event:crypto.randomUUID()}));
  if(!rows.every(r=>valid(r,origin)))throw Error("Invalid metadata.");
  if(!rows.length)return status("No matching prompts.");
  source=tab;
  pending=rows;
  status(rows.map(r=>r.provider+" / "+r.kind+" / "+r.topics.join(", ")).join("\n")+"\nRepeat previews can duplicate counts.");
  el("save").disabled=false;
 }catch(e){status("Check personal confirmation, supported tab and permissions.")}
};
el("save").onclick=async()=>{
 el("save").disabled=true;
 try{
  const tab=await current();
  if(!pending.length||tab.id!==source.id||tab.url!==source.url)throw Error();
  const code=el("code").value.trim();
  el("code").value="";
  if(code){
   if(!/^[a-f0-9]{48}$/.test(code))throw Error();
   await chrome.storage.session.set({pair:{code,expires:Date.now()+900000}});
  }
  const rows=pending;reset();
  for(const row of rows){
   const {pair}=await chrome.storage.session.get("pair");
   if(!pair||Date.now()>=pair.expires||!valid(row,new URL(tab.url).origin))throw Error();
   const reply=await fetch("http://127.0.0.1:47651/topics",{method:"POST",headers:{"X-Pair":pair.code},body:JSON.stringify(row),credentials:"omit",redirect:"error",signal:AbortSignal.timeout(4000)});
   if(reply.status!==204)throw Error();
  }
  status("Sent "+rows.length+" tag sets. Do not resend this chat.");
 }catch{
  reset();await chrome.storage.session.remove("pair");status("Stopped. Check pairing. Some tags may already be saved.");
 }
};
el("stop").onclick=async()=>{
 reset();el("code").value="";
 await chrome.storage.session.clear();await chrome.storage.local.clear();
 status("Extension storage cleared. Stop the desktop listener separately.");
};
