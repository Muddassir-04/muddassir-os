const el=id=>document.getElementById(id);
let pending=[],source;
const status=s=>{el("status").textContent=s};
let epoch=0;
function reset(){
 epoch++;
 pending=[];source=null;el("save").disabled=true;
}
async function current(){
 if(!el("confirm").checked)throw Error("Confirm personal use first.");
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 if(!tab?.url || !Object.hasOwn(providers,new URL(tab.url).origin))throw Error("Open a supported personal chat.");
 return tab;
}
el("confirm").onchange=()=>{reset();status("Preview cleared.");};
el("review").onclick=async()=>{
 reset();
 const ticket=epoch;
 try{
  const tab=await current();
  if(ticket!==epoch)return;
  const [frame]=await chrome.scripting.executeScript({target:{tabId:tab.id},files:["topics.js","scan.js"]});
  if(ticket!==epoch)return;
  const active=await current();
  if(ticket!==epoch)return;
  if(active.id!==tab.id||active.url!==tab.url)return status("Chat changed. Preview again.");
  const origin=new URL(tab.url).origin;
  const rows=frame.result||[];
  if(!rows.every(r=>valid(r,origin)))throw Error("Invalid metadata.");
  if(!rows.length)return status("No matching prompts.");
  source=tab;
  pending=rows;
  status(rows.map(r=>r.provider+" / "+r.kind+" / "+r.topics.join(", ")).join("\n")+"\nThe desk skips unchanged message IDs. Reloads can duplicate counts.");
  el("save").disabled=false;
 }catch(e){if(ticket===epoch)status("Check personal confirmation, supported tab and permissions.")}
};
el("save").onclick=async()=>{
 el("save").disabled=true;
 const ticket=epoch;
 let sent=0;
 try{
  const tab=await current();
  if(ticket!==epoch)return;
  if(!pending.length||tab.id!==source.id||tab.url!==source.url)throw Error();
  const code=el("code").value.trim();
  el("code").value="";
  if(code){
   if(!/^[a-f0-9]{48}$/.test(code))throw Error();
   await chrome.storage.session.set({pair:{code,expires:Date.now()+900000}});
  }
  if(ticket!==epoch)return;
  const rows=pending;pending=[];source=null;
  for(const row of rows){
   const {pair}=await chrome.storage.session.get("pair");
   if(ticket!==epoch)return;
   const active=await current();
   if(ticket!==epoch)return;
   if(tab.id!==active.id||tab.url!==active.url)throw Error();
   if(!pair||Date.now()>=pair.expires||!valid(row,new URL(tab.url).origin))throw Error();
   const reply=await fetch("http://127.0.0.1:47651/topics",{method:"POST",headers:{"X-Pair":pair.code},body:JSON.stringify(row),credentials:"omit",redirect:"error",signal:AbortSignal.timeout(4000)});
   if(ticket!==epoch)return;
   if(reply.status!==204)throw Error();
   sent++;
  }
  status("Sent "+rows.length+" tag sets. The desk ignores duplicate IDs.");
 }catch{
  if(ticket!==epoch)return;
  reset();
  status("Stopped. "+sent+" acknowledged. Check chat and pairing. Preview again before retrying.");
  await chrome.storage.session.remove("pair");
 }
};
el("stop").onclick=async()=>{
 reset();el("code").value="";
 await chrome.storage.session.clear();await chrome.storage.local.clear();
 status("Extension storage cleared. Stop the desktop listener separately.");
};
