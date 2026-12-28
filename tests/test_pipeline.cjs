// Browser-like isolated JS context. No browser profile, network, or session code.
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const run=(ctx,name)=>vm.runInContext(fs.readFileSync(__dirname+'/../bridge/'+name+'.js','utf8'),ctx);
function element(innerText,assistant=false){
 return {innerText,getClientRects:()=>[{}],closest:()=>assistant?{}:null,querySelector:()=>null};
}
for(const host of ['chatgpt.com','claude.ai','gemini.google.com','grok.com']){
 const ctx=vm.createContext({location:{hostname:host},document:{hidden:false,querySelectorAll:()=>[
  element('Explain MCP sample-marker'),element('RAG',true),element('internal Qwen')
 ]}});
 run(ctx,'topics');
 const rows=run(ctx,'scan');
 assert.equal(rows.length,1);
 assert.deepEqual(Object.keys(rows[0]).sort(),['kind','provider','topics']);
 assert.equal(rows[0].topics.join(','),'automation');
 assert.equal(rows[0].kind,'question');
 assert.ok(!JSON.stringify(rows).includes('sample-marker'));
 ctx.document.hidden=true;
 run(ctx,'topics');
 assert.equal(run(ctx,'scan').length,0);
}
