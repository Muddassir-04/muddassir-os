// Browser-like isolated JS context. No browser profile, network, or session code.
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const run=(ctx,name)=>vm.runInContext(fs.readFileSync(__dirname+'/../bridge/'+name+'.js','utf8'),ctx);
function element(innerText,assistant=false){
 return {innerText,getClientRects:()=>[{}],closest:()=>assistant?{}:null,querySelector:()=>null};
}
for(const host of ['chatgpt.com','claude.ai','gemini.google.com','grok.com']){
 const message=element('Explain MCP sample-marker');
 const blocks=[message,element('RAG',true),element('internal Qwen')];
 let id=0;
 const ctx=vm.createContext({location:{hostname:host},document:{hidden:false,querySelectorAll:selector=>selector===({
     'chatgpt.com':'[data-turn="user"]',
     'claude.ai':'[data-testid="user-message"]',
     'gemini.google.com':'user-query',
     'grok.com':'.message-bubble.user'
   })[host]?blocks:[]},
   crypto:{randomUUID:()=>String(++id)}});
 run(ctx,'topics');
 const rows=run(ctx,'scan');
 assert.equal(rows.length,1);
 assert.deepEqual(Object.keys(rows[0]).sort(),['event','kind','provider','topics']);
 assert.equal(rows[0].topics.join(','),'automation');
 assert.equal(rows[0].kind,'question');
 assert.ok(!JSON.stringify(rows).includes('sample-marker'));
 run(ctx,'topics');
 assert.equal(run(ctx,'scan')[0].event,rows[0].event);
 blocks.push(element('Explain MCP another example'));
 const extended=run(ctx,'scan');
 assert.equal(extended[0].event,rows[0].event);
 assert.notEqual(extended[1].event,rows[0].event);
 message.innerText='Explain RAG';
 assert.notEqual(run(ctx,'scan')[0].event,rows[0].event);
 ctx.document.hidden=true;
 run(ctx,'topics');
 assert.equal(run(ctx,'scan').length,0);
}

{
 const {collect}=require("../bridge/scan.js");
 const {tags}=require("../bridge/topics.js");
 const outer=element("Explain RAG and MCP"),child=element("Explain RAG"),other=element("Explain Python");
 child.parentElement=outer;
 const doc={querySelectorAll:s=>s.includes("data-turn")?[outer,other]:[child]};
 assert.deepEqual(collect(doc,"chatgpt.com"),[outer.innerText,other.innerText]);
 assert.deepEqual(collect(doc,"unknown.invalid"),[]);
 for(const value of ["ｅｍａｉｌ","pass\u200bword","client","123 456 789","www.example.invalid"])
   assert.deepEqual(tags("Explain Python "+value),[]);
}
