(()=>{
function tags(text){
 if(typeof text!=="string")return [];
 text=text.normalize("NFKC");
 if(/[\p{Cf}]|\b(?:e-?mails?|smtp|imap|inbox|corporate|employer|workplace|proprietary|restricted|organization|organisation|client|nda|login|passphrase)\b|www\.|:\/\/|\\|(?:\d[\s().+-]*){9}/iu.test(text))return [];
 if(/credential|bearer|private[ _-]?key|\d{9,}|access[ _-]?code|companyonly|staffonly|confidential|internal|customer|https?:\/\/|password|secret|access code|api[ _-]?key|token|@|outlook|gmail|mailbox|sk-/i.test(text))return [];
 return Object.entries({review:/alert|false positive|qwen|outlier/i,drift:/drift|shap|recall|precision/i,retrieval:/\brag\b|retriev/i,automation:/\bmcp\b|n8n|workflow|orchestrat|connector/i,branding:/linkedin|carousel/i,agents:/agentic|ai agents?|langgraph/i,data:/postgres|database|sql|pandas/i,models:/machine learning|scikit|classification|training a model/i,coding:/python|fastapi|debugging/i}).filter(([k,r])=>r.test(text)).map(([k])=>k)
}
function intent(input){
 const s=input.trim().toLowerCase();
 if(/\b(stuck|struggling|blocked|not working|keeps failing|cannot get)\b/.test(s))return "blocked";
 if(s.includes("?")||/^(explain|how|what|why|can|could|help|teach|show|would|should|did)\b/.test(s))return "question";
 if(/\b(i plan|i want|i will|tomorrow|going to|planning|let's)\b/.test(s))return "plan";
 if(/\b(if|never|not|didn't|haven't|suppose|example|pretend|imagine)\b/.test(s))return "unknown";
 if(/^(today )?i (built|created|implemented|finished|deployed|tested|fixed)\b/.test(s))return "built";
 if(/^(today )?i (learned|learnt|studied|practiced)\b/.test(s))return "learned";
 return "unknown";
}

if(typeof module!=="undefined")module.exports={tags,intent};
else globalThis.mosClassify=(text,provider)=>{
 const topics=tags(text);
 return topics.length?{provider,topics,kind:intent(text)}:null;
};
})();
