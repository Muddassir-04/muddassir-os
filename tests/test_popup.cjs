// Offline harness. No actual browser, network, pairing value or provider login.
const assert=require("node:assert/strict");
const vm=require("node:vm");
const fs=require("node:fs");
const nodes=Object.fromEntries(["confirm","code","status","review","save","stop"].map(id=>[id,{value:"",disabled:id==="save"}]));
let executions=0,requests=0,clears=0;
const context=vm.createContext({
 document:{getElementById:id=>nodes[id]}, URL,
 crypto:{randomUUID:()=>"00000000-0000-4000-8000-000000000001"},
 fetch:async()=>{requests++;throw Error("Network forbidden");},
 chrome:{
  tabs:{query:async()=>[{id:1,url:"https://chatgpt.com/c/synthetic"}]},
  scripting:{executeScript:async()=>{
   executions++;
   return [{result:[{provider:"ChatGPT",event:"00000000-0000-4000-8000-000000000001",kind:"question",topics:["retrieval"]}]}];
  }},
  storage:{
   session:{get:async()=>({}),remove:async()=>{},clear:async()=>{clears++}},
   local:{clear:async()=>{clears++}}
  }
 }
});
for(const file of ["worker.js","popup.js"]){
 vm.runInContext(fs.readFileSync(__dirname+"/../bridge/"+file,"utf8"),context);
}
(async()=>{
 await nodes.review.onclick();
 assert.equal(executions,0);
 nodes.confirm.checked=true;
 await nodes.review.onclick();
 assert.equal(executions,1);
 assert.match(nodes.status.textContent,/retrieval/);
 assert.equal(requests,0);
 nodes.confirm.checked=false;
 nodes.confirm.onchange();
 assert.equal(nodes.save.disabled,true);
 nodes.confirm.checked=true;
 await nodes.review.onclick();
 await nodes.save.onclick();
 assert.match(nodes.status.textContent,/Stopped/);
 assert.equal(requests,0);
 await nodes.stop.onclick();
 assert.equal(clears,2);
 let release;
 context.chrome.scripting.executeScript=()=>new Promise(resolve=>{release=resolve});
 const delayed=nodes.review.onclick();
 await new Promise(resolve=>setImmediate(resolve));
 await nodes.stop.onclick();
 release([{result:[{provider:"ChatGPT",event:"00000000-0000-4000-8000-000000000001",kind:"question",topics:["retrieval"]}]}]);
 await delayed;
 assert.equal(nodes.save.disabled,true);
 assert.match(nodes.status.textContent,/cleared/);
 context.chrome.scripting.executeScript=async()=>{
   context.chrome.tabs.query=async()=>[{id:1,url:"https://chatgpt.com/c/other"}];
   return [{result:[]}];
 };
 await nodes.review.onclick();
 assert.equal(nodes.save.disabled,true);
 assert.match(nodes.status.textContent,/Chat changed/);
 assert.equal(requests,0);
})().catch(e=>{console.error(e);process.exitCode=1});
