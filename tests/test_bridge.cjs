const assert=require("node:assert/strict");
const {collect}=require("../bridge/scan.js");
const {valid}=require("../bridge/worker.js");
const {tags,intent}=require("../bridge/topics.js");
function node(innerText,hidden=false){
 return {innerText,getClientRects:()=>hidden?[]:[{}],closest:()=>null,querySelector:()=>null,matches:()=>true};
}
for(const [host,selector] of [["chatgpt.com","data-turn"],["claude.ai","data-testid"],
 ["gemini.google.com","user-query"],["grok.com","message-bubble"]]){
 const doc={querySelectorAll:s=>s.includes(selector)?[node("test MCP"),node("test MCP"),node("RAG",true)]:[]};
 assert.deepEqual(collect(doc,host),["test MCP"]);
}
const heading=node("You said:");
heading.nextElementSibling=node("I learned RAG");
const project={querySelectorAll:s=>s.includes("main h5")?[heading]:[]};
assert.deepEqual(collect(project,"chatgpt.com"),["I learned RAG"]);
heading.nextElementSibling=node("test\nChatGPT said: private");
assert.deepEqual(collect(project,"chatgpt.com"),[]);
assert.deepEqual(tags("companyonly confidential MCP"),[]);
assert.deepEqual(tags("Explain RAG"),["retrieval"]);
assert.equal(intent("MCP is not working"),"blocked");
const event={provider:"Gemini",topics:["retrieval"],kind:"question",event:"00000000-0000-4000-8000-000000000001"};
const origin="https://gemini.google.com";
assert.ok(valid(event,origin));
assert.ok(!valid(event,"https://chatgpt.com"));
assert.ok(!valid({...event,text:"raw"},origin));
assert.ok(!valid({...event,topics:["private"]},origin));

const manifest=require("../bridge/manifest.json");
assert.equal(manifest.content_scripts,undefined);
assert.equal(manifest.background,undefined);
assert.deepEqual(manifest.host_permissions,["http://127.0.0.1:47651/*"]);
assert.ok(manifest.permissions.includes("activeTab"));
for(const word of ["customer","apiKey","internal","mailbox","confidential","companyonly","https://example.invalid"]){
 assert.deepEqual(tags("Explain MCP "+word),[]);
}
