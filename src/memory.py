import insights
import datetime, hashlib, http.server, json, re, secrets, sqlite3, threading, zipfile
from pathlib import Path
PROVIDERS=("ChatGPT","Gemini","Claude","Grok")
TOPICS={
"agents":("AI agents LangGraph","Check that a simulated agent stops when a required approval is missing."),
"data":("SQL databases pandas","Compare row counts before and after joining synthetic datasets."),
"models":("Machine learning classification","Compare a simple baseline with a classifier on held-out synthetic cases."),
"coding":("Python FastAPI debugging","Write a regression test using one minimal failing input."),
"review":("Qwen alert review false positives","Test evidence summaries on synthetic alerts. Compare median review time and missed risks with raw logs."),
"drift":("Model drift precision recall SHAP","Compare new and lost detections by severity on a frozen synthetic test set."),
"retrieval":("RAG retrieval","Test retrieval on synthetic policy questions with and without supporting passages. Count unsupported answers."),
"automation":("MCP n8n workflow orchestration connectors","Simulate empty results from a read-only connector. Count silent successes and duplicate actions."),
"branding":("LinkedIn carousel","Turn one public experiment into a before-and-after lesson with its limitations.")}
PATTERNS=[r'agentic|ai agents?|langgraph',r'postgres|database|sql|pandas',r'machine learning|scikit|classification|training a model',r'python|fastapi|debugging',r'alert|false positive|qwen|outlier',r'drift|shap|recall|precision',r'\brag\b|retriev',r'\bmcp\b|n8n|workflow|orchestrat|connector',r'linkedin|carousel']
def init(db):
    insights.init(db)
    db.execute("CREATE TABLE IF NOT EXISTS interests(provider TEXT,event TEXT,topic TEXT,PRIMARY KEY(provider,event,topic))")
def store(db,p,e,t,kind="unknown"):
    if p not in PROVIDERS or not isinstance(t,list) or not t or any(k not in TOPICS for k in t):raise ValueError()
    with db:
        insights.save(db,p,e,kind)
        return db.executemany("INSERT OR IGNORE INTO interests VALUES(?,?,?)",[(p,e,k) for k in t]).rowcount
def ranked(db):
    init(db)
    return db.execute("SELECT topic,count(*),group_concat(distinct provider) FROM interests GROUP BY topic ORDER BY count(distinct provider) DESC,count(*) DESC,topic").fetchall()
def context(db):
    return [('Interest only / '+p,TOPICS[k][0]+' | '+str(n)+' matches. '+TOPICS[k][1]) for k,n,p in ranked(db)]
def prompts(obj):
    if isinstance(obj,list):
        for x in obj:yield from prompts(x)
    if not isinstance(obj,dict):return
    if str(obj.get('title','')).startswith('Prompted '):yield obj['title'][9:]
    role=obj.get('sender') or obj.get('role') or (obj.get('author') or {}).get('role')
    if role in ('user','human','USER'):
        v=obj.get('text') or obj.get('content') or obj.get('message')
        if isinstance(v,dict):v=v.get('parts',[])
        if isinstance(v,list):v=' '.join(x if isinstance(x,str) else str(x.get('text','')) for x in v if isinstance(x,(str,dict)))
        if isinstance(v,str):yield v
        return
    if role:return
    for name in ('conversations','messages','chat_messages','message','responses','response','chatMessages'):
        if name in obj:yield from prompts(obj[name])
    for node in obj.get('mapping',{}).values():yield from prompts(node)
def load(path,provider,secret,kinds=None):
    limit=100*1024*1024
    def blobs():
        if path.suffix.lower()=='.zip':
            with zipfile.ZipFile(path) as z:
                total=0
                for f in z.infolist():
                    if not re.search(r'(^|/)(conversations(?:-\d+)?|myactivity|messages)\.json$',f.filename,re.I):continue
                    if provider=='Gemini' and 'gemini' not in f.filename.lower():continue
                    total+=f.file_size
                    if total>limit:raise ValueError('100 MB limit. Choose a smaller chat JSON file.')
                    yield z.read(f)
        else:
            if path.stat().st_size>limit:raise ValueError('100 MB limit.')
            yield path.read_bytes()
    found={}
    for b in blobs():
        for text in prompts(json.loads(b.decode('utf-8-sig'))):
            text=text.strip()
            if secret.search(text):continue
            tags=[k for k,r in zip(TOPICS,PATTERNS) if re.search(r,text,re.I)]
            if tags:
                event=hashlib.sha256((provider+':'+text).encode()).hexdigest()
                found[event]=tags
                if kinds is not None:kinds[event]=insights.intent(text)
    return found

def serve(path,token,port=47651):
    import time
    deadline=time.monotonic()+900
    from collections import deque
    recent=deque()
    lock=threading.Lock()
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_POST(self):
            self.connection.settimeout(4)
            if time.monotonic()>=deadline or self.path!='/topics' or not secrets.compare_digest(self.headers.get('X-Pair',''),token):
                self.send_error(403);return
            with lock:
                now=time.monotonic()
                while recent and now-recent[0]>=60:
                    recent.popleft()
                if len(recent)>=120:
                    self.send_error(429);return
                recent.append(now)
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<1024:raise ValueError()
                data=json.loads(self.rfile.read(n))
                if set(data) not in ({'event','topics','provider'},{'event','topics','provider','kind'}) or not re.fullmatch('[0-9a-f-]{36}',data['event']):raise ValueError()
                if time.monotonic()>=deadline:
                    self.send_error(403);return
                db=sqlite3.connect(path)
                try:
                    init(db)
                    store(db,data['provider'],data['event'],data['topics'],data.get('kind','unknown'))
                finally:db.close()
            except Exception:
                self.send_error(400);return
            self.send_response(204);self.end_headers()
    server=http.server.ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.daemon_threads=False
    server.get_request_original=server.get_request
    def bounded_request():
        conn,addr=server.get_request_original()
        conn.settimeout(4)
        return conn,addr
    server.get_request=bounded_request
    server.deadline=deadline
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server

def panel(app,db,secret):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    from tkinter.scrolledtext import ScrolledText
    import workflow
    if getattr(app,'topics_window',None) and app.topics_window.winfo_exists():
        app.topics_window.lift();return
    init(db)
    w=tk.Toplevel(app);app.topics_window=w;w.title('Chat topics  /  Local only');w.geometry('830x600')
    ttk.Label(w,text="Personal chats only. Choose the source before importing. No mailbox or corporate exports.").pack(pady=10)
    bar=ttk.Frame(w);bar.pack()
    src=ttk.Combobox(bar,values=PROVIDERS,state='readonly',width=12);src.current(0);src.pack(side='left')
    code=tk.StringVar()
    ttk.Entry(w,textvariable=code,state='readonly',width=58).pack(pady=10)
    status=tk.StringVar(value='Listener off. Start to pair the optional extension.')
    ttk.Label(w,textvariable=status).pack()
    out=ScrolledText(w,wrap='word',font=('Segoe UI',11),padx=10,pady=10)
    out.pack(fill='both',expand=True,padx=14,pady=12)
    def refresh():
        out.delete('1.0','end')
        out.insert('end','TOPICS  /  Ranked by provider count, then matches. Interest only.\n\n')
        for key,n,p in ranked(db):
            title,tip=TOPICS[key]
            out.insert('end',f'{title}  |  {n} matches  |  {p}\n{tip}\n\n')
        if not ranked(db):out.insert('end','No matches yet. Import a chat JSON or ZIP, or start the listener and pair the browser extension.')
    def ingest():
        if not messagebox.askyesno("Personal data only","Confirm this is an approved personal chat export with no organizational material.",parent=w,default="no"):return
        f=filedialog.askopenfilename(parent=w,filetypes=[('Chat exports','*.zip *.json')])
        if not f:return
        kinds={}
        try:items=load(Path(f),src.get(),secret,kinds)
        except Exception:return messagebox.showerror('Import','Unsupported, oversized or invalid chat file. See README.',parent=w)
        count=sum(store(db,src.get(),e,t,'unknown') for e,t in items.items())
        status.set(f'{count} new topic matches. Zero may mean duplicates, unsupported format or no matching topics.')
        refresh()
    def toggle():
        if getattr(app,'listener',None):
            app.listener.shutdown();app.listener.server_close();app.listener=None
            code.set('');status.set('Listener off');return
        token=secrets.token_hex(24)
        try:app.listener=serve(db.execute('PRAGMA database_list').fetchone()[2],token)
        except OSError:return status.set('Port 47651 unavailable. Listener off.')
        code.set(token);status.set('Listening for up to 15 minutes. Copy the code above into the extension.')
    def propose():
        workflow.setup(db)
        available=[k for k,n,p in ranked(db) if k!='branding']
        if not available:return status.set("No engineering topics yet.")
        key=available[0]
        impact={"review":"Reviewer workload and missed risks","drift":"Detection reliability after behavior changes","retrieval":"Unsupported answers during analyst research","automation":"Manual rework from silent failures"}.get(key, insights.NAMES[key]+" workflow needs validation")
        problem="Hypothesis only / "+impact
        test=TOPICS[key][1]+" Compare against the current baseline. Stop for added high-severity misses. Require human review."
        if messagebox.askyesno("Add to Experiment backlog?",problem+"\n\n"+test+"\n\nInterest alone does not establish business impact.",parent=w):
            day=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5,minutes=30))).date().isoformat()
            status.set("Added to Daily review > Experiment backlog" if workflow.promote(db,day,problem,test) else "Already suggested today")
    ttk.Button(w,text='Preview controlled experiment for top engineering topic',command=propose).pack(before=out)
    ttk.Button(w,text='Learning review and Qwen coaching',command=lambda:insights.panel(w,db)).pack(before=out)
    def clear():
        if getattr(app,'listener',None):return status.set("Stop the listener before forgetting tags.")
        if messagebox.askyesno('Forget',f'Remove saved topic matches for {src.get()}?',parent=w):
            with db:
                db.execute('DELETE FROM signals WHERE provider=?',(src.get(),))
                db.execute('DELETE FROM interests WHERE provider=?',(src.get(),))
            refresh()
    def close():
        if getattr(app,'listener',None):toggle()
        w.destroy()
    def tick():
        if getattr(app,'listener',None):
            import time
            if time.monotonic()>=app.listener.deadline:toggle()
            else:refresh()
        w.after(8000,tick)
    for text,fn in [('Import JSON / ZIP',ingest),('Start / stop listener',toggle),('Refresh',refresh),('Forget source',clear)]:
        ttk.Button(bar,text=text,command=fn).pack(side='left',padx=4)
    w.protocol('WM_DELETE_WINDOW',close);refresh();tick()
