import privacy
"""Tk integration for the existing daily desk."""
import ctypes
import datetime as dt
import queue
import sqlite3
import sys
import threading
import tkinter as tk
from tkinter import simpledialog, messagebox
from tkinter.scrolledtext import ScrolledText
import chief
import desk
import memory
import workflow


def hotkey(events):
    from ctypes import wintypes
    user = ctypes.windll.user32
    if not user.RegisterHotKey(None,1,0x4003,0x20):
        events.put("Use + Note or desk F8")
        return
    events.put('Ctrl+Alt+Space ready')
    msg = wintypes.MSG()
    try:
        while user.GetMessageW(ctypes.byref(msg),None,0,0)>0:
            if msg.message==0x0312:
                events.put("open")
    finally:
        user.UnregisterHotKey(None,1)


def attach(app,db):
    chief.setup(db)
    now = lambda: dt.datetime.now(desk.IST)
    today = lambda: now().date()
    bar = tk.Frame(app,bg="#102b36")
    bar.pack(fill="x",padx=24,pady=5)
    events = queue.Queue()
    widget = tk.Toplevel(app)
    widget.title("Muddassir • Quick dump")
    widget.attributes("-topmost",True)
    widget.geometry("+%d+%d"%(max(0,app.winfo_screenwidth()-520),max(0,app.winfo_screenheight()-300)))
    widget.configure(bg="#102b36")
    status = tk.StringVar(value="Private • no company data")
    field = tk.Entry(widget,font=("Segoe UI",12),width=37)
    tools = tk.Frame(widget,bg="#102b36")
    tools.pack(fill="x")
    def reveal():
        widget.deiconify()
        widget.lift()
        field.pack(fill="x",padx=8,pady=8)
        field.focus_force()
    def commit(event):
        try:
            text = field.get().strip()
            if not text:
                return
            count = desk.capture(db,text)
            field.delete(0,"end")
            status.set("Saved" if count else "Duplicate skipped")
            field.pack_forget()
        except (sqlite3.Error,ValueError):
            status.set("Check text or database")
    def quick(event):
        reveal()
        return "break"
    app.bind_all("<F8>",quick)
    field.bind("<Return>",commit)
    field.bind("<Escape>",lambda e:field.pack_forget())
    tk.Button(tools,text="+ Note",command=reveal,bg="#90e4cf").pack(side="left")
    tk.Button(tools,text="Desk",command=lambda:(app.deiconify(),app.lift())).pack(side="right")
    tk.Label(tools,textvariable=status,bg="#102b36",fg="white").pack(side="left",padx=8)
    widget.protocol("WM_DELETE_WINDOW",widget.withdraw)
    if sys.platform=="win32":
        threading.Thread(target=hotkey,args=(events,),daemon=True).start()
    import extras
    def voice():
        if getattr(app,"recording",None) and app.recording.is_alive():
            return
        if messagebox.askyesno("Offline voice","Record 10 seconds now? Keep company information out. Review before saving.",parent=widget):
            status.set("Loading voice model")
            app.recording=threading.Thread(target=extras.dictate,args=(events,),daemon=True)
            app.recording.start()
    def tray():
        if not getattr(app,"tray_icon",None):
            try:
                app.tray_icon=extras.tray(events)
            except Exception:
                status.set("Tray unavailable")
                reveal()
    tk.Button(tools,text="Mic",command=voice,state="disabled").pack(side="right")
    tk.Button(bar,text="Tray unavailable",state="disabled",command=tray,bg="#d8f4ef",relief="flat").pack(side="right")
    def poll():
        while not events.empty():
            event = events.get()
            if isinstance(event,tuple):
                reveal()
                field.insert("end"," "+event[1])
                status.set("Review before Enter" if event[1] else "No speech detected")
            elif event=="desk":
                app.deiconify()
                app.lift()
            elif event=="open":
                reveal()
            else:
                status.set(event)
        app.after(150,poll)
    poll()
    def schedule():
        try:
            if db.execute("SELECT 1 FROM os_options WHERE name='reviews'").fetchone():
                chief.due(db,now())
        except sqlite3.Error:
            status.set("Review save failed")
        app.after(60000,schedule)
    db.execute("CREATE TABLE IF NOT EXISTS os_options(name TEXT PRIMARY KEY)")
    schedule()

    def dashboard(search=False):
        w = tk.Toplevel(app)
        w.title("Chief of Staff   /   Private workspace")
        w.geometry("920x560")
        w.configure(bg="#102b36")
        nav = tk.Frame(w,bg="#102b36")
        nav.pack(side="left",fill="y",padx=10,pady=14)
        out = ScrolledText(w,wrap="word",font=("Segoe UI",11),padx=18,pady=16,bg="#f4f8f7")
        out.pack(fill="both",expand=True,padx=10,pady=14)
        def show(text):
            out.config(state="normal")
            out.delete("1.0","end")
            out.insert("end",text)
            out.config(state="disabled")
        def ask(prompt):
            return simpledialog.askstring("Private workspace",prompt,parent=w)
        def learning():
            items = chief.priorities(db,today())
            show("Practice suggestions • last 30 days • interests do not establish proficiency\n\n"+
                 "\n\n".join(text for _,_,text in items or [(0,"","No recent evidence.")]))
        def lab():
            rows = db.execute("""SELECT id,problem,metric,baseline,trial,added_misses,cases,decision
                FROM opportunities LEFT JOIN os_experiments ON opportunity=id ORDER BY id DESC""")
            show("Hypotheses only • review time in seconds per case\n\n"+"\n\n".join(
                f"#{i}   {p}\n{m}\n"+(f"{b}s → {t}s • {n} cases • {a} added critical misses • {d}" if d else "Awaiting trial")
                for i,p,m,b,t,a,n,d in rows))
        def propose():
            key = next((k for n,k,_ in chief.priorities(db,today()) if n and k!="branding"),"review")
            title,tip = memory.TOPICS[key]
            plan = tip+" Use identical synthetic cases. Measure median seconds per review and added critical misses. Confirm reviewer need first."
            if messagebox.askyesno("Add hypothesis?",title+"\n"+plan,parent=w):
                workflow.promote(db,today().isoformat(),"Could assisted review save time? "+title,plan)
                lab()
        def measure():
            raw = ask("Enter five space-separated values for a synthetic trial\nID, baseline seconds, assisted seconds, added critical misses, cases")
            if raw:
                i,b,t,a,n = raw.split()
                show(chief.experiment(db,int(i),float(b),float(t),int(a),int(n)))
        def studio():
            show("Draft calendar • review manually • no publishing\n\n"+"\n\n".join(
                d+"  /  "+k+"\n"+s for d,k,s in db.execute("SELECT * FROM os_drafts ORDER BY day DESC")))
        def newdraft():
            choices = list(chief.EXAMPLES)
            recommended = next((k for _,k,_ in chief.priorities(db,today()) if k in choices),"automation")
            key = ask("Choose a fictional example from "+", ".join(choices)+"\nSuggested topic — "+recommended)
            if key in choices:
                day = ask("Draft calendar date YYYY-MM-DD. One draft per date.")
                if day:
                    chief.draft(db,dt.date.fromisoformat(day),key)
                    studio()
        def rag():
            import recall
            query=simpledialog.askstring("Ask memory","Search saved notes offline. Try 'blocked' or 'planned automation'.",parent=w)
            if query:
                show(recall.lookup(db,query))
        def toggle():
            active = db.execute("SELECT 1 FROM os_options WHERE name='reviews'").fetchone()
            if messagebox.askyesno("Local reviews",("Disable" if active else "Enable")+" automatic private daily and Friday snapshots at 17:35 IST while open? Copies stay in SQLite.",parent=w):
                with db:
                    if active:
                        db.execute("DELETE FROM os_options WHERE name='reviews'")
                    else:
                        db.execute("INSERT OR IGNORE INTO os_options VALUES('reviews')")
                show("Snapshots disabled. Existing copies retained." if active else "Snapshots enabled. Check archive in one minute.")
        def erase_reviews():
            if messagebox.askyesno("Remove snapshots","Delete all review snapshots and stop automatic reviews? Notes and exported files remain.",parent=w,default="no"):
                with db:
                    db.execute("DELETE FROM os_options WHERE name='reviews'")
                    db.execute("DELETE FROM os_reviews")
                show("Snapshots removed. Original notes retained.")
        def archive():
            show("\n\n".join(p.upper()+"\n"+body for p,body in db.execute(
                "SELECT period,body FROM os_reviews ORDER BY ending DESC LIMIT 12")) or "No saved reviews.")
        def safe(fn):
            try:
                fn()
            except sqlite3.IntegrityError:
                show("A record already exists. It was preserved.")
            except (sqlite3.Error,ValueError,OverflowError):
                show("Check the values, date, record ID and database availability.")
        for title,fn in [
            ("Practice priorities",learning),("Ask memory",rag),("Experiment lab",lab),
            ("Add hypothesis",propose),("Record trial",measure),("LinkedIn studio",studio),
            ("Create draft",newdraft),("Today",lambda:show(chief.review(db,today()))),
            ("Last seven days",lambda:show(chief.review(db,today(),True))),
            ("Toggle snapshots",toggle),("Review archive",archive),("Clear snapshots",erase_reviews)]:
            tk.Button(nav,text=title,command=lambda f=fn:safe(f),relief="flat",bg="#d8f4ef",width=20).pack(fill="x",pady=3)
        learning()
        if search:
            w.after(100,lambda:safe(rag))
    def open_memory():
        app.deiconify()
        dashboard(search=True)
    tk.Button(tools,text="Ask memory",command=open_memory,bg="#90e4cf").pack(side="left",padx=3)
    for text,fn in [("Quick dump   F8",reveal),("Ask memory",open_memory),("Chief of Staff",dashboard),("Minimize desk",app.iconify)]:
        tk.Button(bar,text=text,command=fn,bg="#90e4cf",relief="flat",padx=12).pack(side="left",padx=3)
