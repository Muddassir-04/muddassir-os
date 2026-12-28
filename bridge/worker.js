const providers={"https://chatgpt.com":"ChatGPT","https://gemini.google.com":"Gemini","https://claude.ai":"Claude","https://grok.com":"Grok"};
const allowed=new Set("review drift retrieval automation branding agents data models coding".split(" "));
function valid(data,origin){
 return !!data && !!providers[origin] && providers[origin]===data.provider &&
   Object.keys(data).sort().join(",")==="event,kind,provider,topics" &&
   typeof data.event==="string" && /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(data.event) &&
   ["blocked","question","plan","learned","built","unknown"].includes(data.kind) &&
   Array.isArray(data.topics) && data.topics.length>0 && data.topics.length<=allowed.size &&
   data.topics.every(t=>allowed.has(t));
}
if(typeof module!=="undefined")module.exports={valid};
