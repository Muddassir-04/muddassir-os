(()=>{
// Keep drafts, assistant responses and whole-page text out of extraction.
const sources = {
 "chatgpt.com":["ChatGPT",['[data-message-author-role="user"]','[data-turn="user"]','[data-testid="user-message"]']],
 "claude.ai":["Claude",['[data-testid="user-message"]','[data-message-author-role="user"]']],
 "gemini.google.com":["Gemini",["user-query",'[data-test-id="user-query"]']],
 "grok.com":["Grok",['[data-testid="user-message"]','[data-message-author-role="user"]','.message-bubble.user']]
};
function collect(doc,host){
 const texts=new Set();
 function add(el){
   if(!el || !el.getClientRects().length ||
      el.closest('[contenteditable="true"],form,[data-message-author-role="assistant"],[data-turn="assistant"]') ||
      el.querySelector('textarea,[contenteditable="true"],[data-message-author-role="assistant"],[data-turn="assistant"]'))return;
   const text=el.innerText.trim();
   if(text && text.length<=8000)texts.add(text);
 }
 if(!sources[host])return [];
 for(const selector of sources[host][1]){
   for(const node of doc.querySelectorAll(selector))add(node);
   if(texts.size)break;
 }
 if(!texts.size && host==="chatgpt.com"){
   for(const h of doc.querySelectorAll('main h5, main h6, main [role="heading"], [role="main"] h5, [role="main"] h6')){
     if(!/^You said:?\s*$/i.test(h.innerText.trim()))continue;
     const body=h.nextElementSibling;
     if(body && body.matches('div,p') && !body.querySelector('h1,h2,h3,h4,h5,h6,[role="heading"]') &&
        !/ChatGPT said:|You said:/i.test(body.innerText))add(body);
   }
 }
 return [...texts];
}
if(typeof module!=="undefined")module.exports={collect};
else {
 const host=location.hostname;
 if(document.hidden || !Object.hasOwn(sources,host))return [];
 return collect(document,host).slice(-60).map(t=>globalThis.mosClassify(t,sources[host][0])).filter(Boolean);
}
})();
