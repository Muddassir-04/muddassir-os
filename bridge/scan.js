(()=>{
// Keep drafts, assistant responses and whole-page text out of extraction.
const sources = {
 "chatgpt.com":["ChatGPT",['[data-message-author-role="user"]','[data-turn="user"]','[data-testid="user-message"]']],
 "claude.ai":["Claude",['[data-testid="user-message"]','[data-message-author-role="user"]']],
 "gemini.google.com":["Gemini",["user-query",'[data-test-id="user-query"]']],
 "grok.com":["Grok",['[data-testid="user-message"]','[data-message-author-role="user"]','.message-bubble.user']]
};
function collect(doc,host,nodes=new Map()){
 const texts=new Set();
 function add(el){
   if(!el || typeof el.innerText!=="string" || !el.getClientRects().length ||
      el.closest('[contenteditable]:not([contenteditable="false"]),[aria-hidden="true"],[hidden],form,[data-message-author-role="assistant"],[data-turn="assistant"]') ||
      el.querySelector('textarea,[contenteditable]:not([contenteditable="false"]),[aria-hidden="true"],[hidden],[data-message-author-role="assistant"],[data-turn="assistant"]'))return;
   const text=el.innerText.trim();
   if(text && text.length<=8000 && !texts.has(text)){texts.add(text);nodes.set(text,el);}
 }
 if(!Object.hasOwn(sources,host))return [];
 for(const selector of sources[host][1]){
   for(const node of doc.querySelectorAll(selector))add(node);

 }
 if(!texts.size && host==="chatgpt.com"){
   for(const h of doc.querySelectorAll('main h5, main h6, main [role="heading"], [role="main"] h5, [role="main"] h6')){
     if(!/^You said:?\s*$/i.test(h.innerText.trim()))continue;
     const body=h.nextElementSibling;
     if(body && body.matches('div,p') && !body.querySelector('h1,h2,h3,h4,h5,h6,[role="heading"]') &&
        !/ChatGPT said:|You said:/i.test(body.innerText))add(body);
   }
 }
 // Mixed page layouts can expose both a wrapper and its child.
 const entries=[...nodes.entries()];
 const elements=new Set(nodes.values());
 return entries.filter(([,node])=>{
   for(let p=node.parentElement;p;p=p.parentElement)if(elements.has(p))return false;
   return true;
 }).sort(([,a],[,b])=>{
   const pos=a.compareDocumentPosition?.(b)||0;
   return pos&4?-1:pos&2?1:0;
 }).map(([text])=>text);
}
if(typeof module!=="undefined")module.exports={collect};
else {
 const host=location.hostname;
 if(document.hidden || !Object.hasOwn(sources,host))return [];
 // The extension's isolated world survives popup closes for this document.
 // Weak keys release detached message nodes. Never retain prompt strings.
 const state=globalThis.mosPreviewState ??= {events:new WeakMap()};
 const nodes=new Map();
 const rows=[];
 for(const text of collect(document,host,nodes).slice(-60)){
   const tags=globalThis.mosClassify(text,sources[host][0]);
   if(!tags)continue;
   const node=nodes.get(text);
   const signature=JSON.stringify(tags);
   let cached=state.events.get(node);
   if(!cached || cached.signature!==signature){
     cached={signature,event:crypto.randomUUID()};
     state.events.set(node,cached);
   }
   rows.push({...tags,event:cached.event});
 }
 return rows;
}
})();
