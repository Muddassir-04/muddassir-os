import privacy
import re, collections, datetime, threading, queue
import local_ai
LABELS = {'blocked':'Possible blocker','plan':'Intention','question':'Question','built':'Reported work','learned':'Reported learning','unknown':'Topic only'}
def intent(s):
    s=s.lower().strip()
    if re.search(r"\b(stuck|struggling|blocked|not working|keeps failing|cannot get)\b",s):return 'blocked'
    if '?' in s or re.match(r'^(explain|how|what|why|can|could|help|teach|show|would|should|did)\b',s):return 'question'
    if re.search(r"\b(i plan|i want|i will|tomorrow|going to|planning|let's)\b",s):return 'plan'
    if re.search(r"\b(if|never|not|didn't|haven't|suppose|example|pretend|imagine)\b",s):return 'unknown'
    if re.match(r'^(today )?i (built|created|implemented|finished|deployed|tested|fixed)\b',s):return 'built'
    if re.match(r'^(today )?i (learned|learnt|studied|practiced)\b',s):return 'learned'
    return 'unknown'

def init(db):
    db.execute("CREATE TABLE IF NOT EXISTS signals(provider TEXT,event TEXT,kind TEXT,seen TEXT,PRIMARY KEY(provider,event))")
def save(db,p,e,kind):
    if kind not in LABELS:raise ValueError()
    db.execute("INSERT OR IGNORE INTO signals VALUES(?,?,?,?)",(p,e,kind,datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5,minutes=30))).date().isoformat()))

NAMES={'review':'Alert review / Qwen','automation':'Automation / MCP','retrieval':'Retrieval / RAG','drift':'Drift / metrics','branding':'LinkedIn','agents':'AI agents','data':'Data engineering','models':'Model development','coding':'Software development'}
def groups(db):
    init(db)
    sql="""SELECT i.provider,i.event,coalesce(s.kind,'unknown'),group_concat(i.topic),max(s.seen)
    FROM interests i LEFT JOIN signals s USING(provider,event)
    GROUP BY i.provider,i.event"""
    return [(p,k,sorted(t.split(',')),day) for p,e,k,t,day in db.execute(sql)]
def summary(db):
    events=groups(db)
    if not events:return 'No captured topics yet. Open Chat topics to connect a browser or import an export.'
    lines=[f'{len(events)} source events across {len(set(p for p,*_ in events))} providers. Repeated tests can inflate counts.']
    counts=collections.Counter((k,tuple(t)) for p,k,t,d in events)
    for k in LABELS:
        for (kind,topics),n in counts.most_common():
            if k!=kind:continue
            sources=sorted({p for p,l,t,d in events if l==k and tuple(t)==topics})
            lines.append(f'{LABELS[k]}  |  {n}  |  {", ".join(sources)}\n'+' + '.join(NAMES[x] for x in topics))
    lines.append('NEXT EXPERIMENT')
    if any(k=='blocked' for _,k,_,_ in events):
        top=collections.Counter(x for _,k,t,_ in events if k=='blocked' for x in t).most_common(1)[0]
        lines.append(f'{NAMES[top[0]]} has {top[1]} possible blocker signals. Reproduce one failure on synthetic input and compare expected and actual output. Confirm it is still open.')
    elif any({'automation','retrieval'}<=set(t) for _,_,t,_ in events):
        lines.append('Try a read-only MCP lookup over ten fictional policy questions. Compare RAG with and without the correct source. Count unsupported answers and test a missing document.')
    else:
        import memory
        lines.append(memory.TOPICS[collections.Counter(x for _,_,t,_ in events for x in t).most_common(1)[0][0]][1])
    return '\n\n'.join(lines)

def coach(text):
    result=local_ai.call('chat',messages=[{'role':'system','content':'MCP means Model Context Protocol. RAG means retrieval-augmented generation. Use only the acronyms. Suggest one concrete 20-minute practice exercise for an AI engineer using synthetic data only. Give a sample input, expected output and one failure check. Never infer skill level or claim work was done. No email, account access or publishing.'},{'role':'user','content':text[:1700]}],stream=False,think=False,options={'num_predict':240,'temperature':0})
    answer=result['message']['content'].strip()
    if re.search(r"multiple choice|mcp\s*\((?!model context protocol)|rag\s*\((?!retrieval[- ]augmented generation)|mailbox|outlook|gmail",answer,re.I):
        return "Generated text failed the terminology check. Use the experiment below."
    return answer

def panel(parent,db):
    import tkinter as tk
    from tkinter.scrolledtext import ScrolledText
    from tkinter import ttk
    w=tk.Toplevel(parent);w.title('Learning review | Local');w.geometry('780x560')
    bar=ttk.Frame(w);bar.pack(fill='x',pady=8)
    view=ScrolledText(w,font=('Segoe UI',11),wrap='word',padx=15,pady=12)
    view.pack(fill='both',expand=True)
    def show(s):
        view.config(state='normal');view.delete('1.0','end');view.insert('end',s);view.config(state='disabled')
    def refresh():show(summary(db))
    def generate():
        text=summary(db)
        if not groups(db):return refresh()
        if not privacy.approve(w,text[:1700]):return
        q=queue.Queue()
        def work():
            try:q.put(coach(text))
            except Exception:q.put('No local response. Check Ollama and qwen3:1.7b.')
        def poll():
            if q.empty():w.after(200,poll);return
            btn.config(state='normal');show('QWEN  /  Suggested practice, verify before use\n\n'+q.get()+'\n\n'+text)
        btn.config(state='disabled');show('Generating locally with Qwen...')
        threading.Thread(target=work,daemon=True).start();poll()
    ttk.Button(bar,text='Refresh',command=refresh).pack(side='left')
    btn=ttk.Button(bar,text='Ask local Qwen for an exercise',command=generate);btn.pack(side='left')
    ttk.Label(bar,text='  Inferred signals only. Excluded from reports.').pack(side='left')
    refresh()
