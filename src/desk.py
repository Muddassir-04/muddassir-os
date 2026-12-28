import privacy
"""Muddassir OS - local capture and retrieval. Standard library only."""
from pathlib import Path
import datetime as dt
import re
import sqlite3
import memory
import sys, threading, queue, local_ai

ROOT = Path(__file__).resolve().parent
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
FILES = ()
RULES = [
    (r"false positive|qwen|alert|phishing|document access|outlier", "Security review", "Compare raw evidence and summaries on matched synthetic cases. Count misses and time each decision."),
    (r"drift|shap|recall|precision", "Model evaluation", "Compare the IDs of newly missed cases against the baseline and group them by severity."),
    (r"\brag\b|retriev", "Retrieval", "Run one source-specific question with no context, retrieved text and the known answer passage."),
    (r"\bmcp\b|connector|n8n|orchestrat|retry", "Orchestration", "Test one read-only lookup with a missing ID. Check whether the workflow reports the missing result."),
    (r"linkedin|carousel|post idea", "LinkedIn", "Draft a question, one public example and a test readers can try. Check for confidential details."),
    (r"companyonly|staffonly", "Experiment", "Identify one repeated task and measure its current duration using approved evidence.")
]
SECRET = privacy.BLOCK
def connect(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS notes(stamp TEXT, kind TEXT, note TEXT, UNIQUE(stamp,kind,note))")
    return db

def capture(db, text, day=None):
    day = day or dt.datetime.now(IST).date().isoformat()
    if SECRET.search(text):
        raise ValueError("Possible private or restricted text. Remove it before saving.")
    added = 0
    with db:
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            kind, sep, body = line.partition(":")
            kind = kind.lower().strip()
            if not sep or kind not in ("done","learned","idea","blocked","plan","note"):
                kind, body = "note", line
            if not body.strip():
                raise ValueError("Add text after each label.")
            added += db.execute("INSERT OR IGNORE INTO notes VALUES(?,?,?)",(day,kind,body.strip())).rowcount
    return added

def tokens(s):
    return set(re.findall(r"[a-z0-9]{2,}",s.lower())) - set("the an and of to for in my on how do did can is with what today about was it from this have me".split())

def find(db, query):
    words = tokens(query)
    if not words:
        return "Enter a topic such as Qwen or drift."
    rows = [(f"{d} / {k}",n) for d,k,n in db.execute("SELECT * FROM notes ORDER BY rowid DESC")]
    rows.extend(memory.context(db))
    for name in FILES:
        path = ROOT/(name+".md")
        if path.exists():
            lines = path.read_text(encoding="utf-8-sig",errors="replace").splitlines()
            rows.extend((name+".md",s) for s in lines if s.strip())
    query_vector = local_ai.vector(words)
    hits = [(local_ai.score(query_vector,local_ai.vector(tokens(s+' '+src))),src,s) for src,s in rows]
    hits.sort(key=lambda h:h[0], reverse=True)
    return "\n\n".join(src+"\n"+s for score,src,s in hits[:6] if score) or "No matching notes or profile lines."

def brief(db, day=None):
    day = day or dt.datetime.now(IST).date().isoformat()
    rows = list(db.execute("SELECT kind,note FROM notes WHERE stamp=? ORDER BY rowid",(day,)))
    parts = [day+"  /  India time"]
    for k in ("blocked","done","learned","plan","idea","note"):
        items = [s for kind,s in rows if kind==k]
        if items:
            parts.append(k.upper()+"\n" + "\n".join("- "+s for s in items))
    if not rows:
        parts.append("No entries today. Start with one thing you tried.")
    focus = next((s for k,s in reversed(rows) if k=="blocked"),None)
    if focus:
        action = "Blocker\nReproduce the smallest failing case and record expected and actual results for "+focus
    else:
        action = next((name+"\n"+tip for _,s in reversed(rows) for pattern,name,tip in RULES if re.search(pattern,s,re.I)),
                      "Planning\nChoose one Experiment workflow and record what a successful result looks like.")
    return "\n\n".join(parts+["SUGGESTED NEXT STEP  /  "+action])

def gui(db):
    import tkinter as tk
    from tkinter.scrolledtext import ScrolledText
    app = tk.Tk()
    app.title("Muddassir OS  |  Chief of Staff")
    app.geometry("820x700")
    app.minsize(780,490)
    app.configure(bg="#102b36")
    def label(s,size,color):
        tk.Label(app,text=s,bg="#102b36",fg=color,font=("Segoe UI",size,"bold")).pack(anchor="w",padx=24,pady=5)
    label("Muddassir OS   /   Lab   /   Synthetic notes only",20,"white")
    label("LOCAL ONLY   /   NO EMAIL     •     Private notes     •     Leave out credentials and company data",10,"#8ce2cf")
    label("One item per line. Optional labels include Done, Learned, Plan, Idea and Blocked followed by a colon.",9,"white")
    entry = ScrolledText(app,height=5,wrap="word",font=("Segoe UI",11),padx=12,pady=10)
    entry.pack(fill="x",padx=24,pady=6)
    bar = tk.Frame(app,bg="#102b36")
    bar.pack(fill="x",padx=24,pady=6)
    import workflow
    tk.Button(app,text='Chat topics    /    Connect personal chats or import history',command=lambda:memory.panel(app,db,SECRET),bg='#d8f4ef',relief='flat').pack(fill='x',padx=24,pady=3)
    tk.Button(app,text="Daily review    /    Word report     +     LinkedIn ideas     +     Experiment backlog",command=lambda:workflow.panel(app,db,dt.datetime.now(IST).date().isoformat(),SECRET),bg="#d8f4ef",relief="flat",pady=6).pack(fill="x",padx=24)
    import cockpit
    cockpit.attach(app,db)
    output = ScrolledText(app,wrap="word",font=("Segoe UI",11),padx=16,pady=15,bg="#f4f8f7",fg="#112e39")
    output.pack(fill="both",expand=True,padx=24,pady=14)
    def show(s):
        output.configure(state="normal")
        output.delete("1.0","end")
        output.insert("end",s)
        output.configure(state="disabled")
    def analyze(s):
        if SECRET.search(s):
            show("Remove restricted text first.")
            return
        import organizer
        try:
            draft=organizer.suggest(s)
        except ValueError as exc:
            return show(str(exc))
        tips="Offline rules suggested these labels. Check plans and completed work before saving. Uncertain items stay under Note."
        def review():
            w=tk.Toplevel(app)
            w.title("Review local suggestions")
            tk.Label(w,text="Check every line against your original. Only the editable draft will be saved.").pack(pady=8)
            orig=ScrolledText(w,height=4,wrap="word")
            orig.insert("1.0",s)
            orig.config(state="disabled")
            orig.pack()
            box=ScrolledText(w,height=7,wrap="word")
            box.insert("1.0",draft)
            box.pack()
            info=ScrolledText(w,height=3,wrap="word")
            info.insert("1.0",tips)
            info.config(state="disabled")
            info.pack()
            msg=tk.StringVar()
            tk.Label(w,textvariable=msg).pack()
            def save():
                try:
                    n=capture(db,box.get("1.0","end").strip())
                except (ValueError,sqlite3.Error) as e:
                    msg.set(str(e))
                    return
                w.destroy()
                show(f"{n} new entries saved. Original left in editor for reference.\n\n"+tips+"\n\n"+brief(db))
            tk.Button(w,text="Save reviewed lines",command=save).pack(pady=6)
        review()
    ai=tk.Button(bar,text="Organize",command=lambda:analyze(entry.get("1.0","end").strip()),bg="#90e4cf",relief="flat",padx=8,pady=7)
    ai.pack(side="left")
    def run(mode):
        s = entry.get("1.0","end").strip()
        try:
            if mode=="Save notes":
                count = capture(db,s)
                entry.delete("1.0","end")
                show(f"{count} new entries saved. Same-day duplicates skipped.\n\n"+brief(db))
            elif mode=="Find related":
                show(find(db,s))
            elif mode=="Briefing":
                import briefing
                show(briefing.daily(db,dt.datetime.now(IST).date()))
            elif mode=="History":
                show("\n\n".join(brief(db,d) for d, in db.execute("SELECT DISTINCT stamp FROM notes ORDER BY stamp DESC")) or "No saved entries.")
            else:
                show(brief(db))
        except (ValueError,sqlite3.Error) as exc:
            show(str(exc))
    for mode in ("Save notes","Find related","Briefing","Today","History"):
        tk.Button(bar,text=mode,command=lambda m=mode:run(m),font=("Segoe UI",10,"bold"),bg="#90e4cf" if mode=="Save notes" else "white",relief="flat",padx=12,pady=6).pack(side="left",padx=3)
    run("Briefing")
    entry.focus_set()
    return app

if __name__=="__main__":
    db = connect(privacy.database(create=True))
    if len(sys.argv)==1:
        gui(db).mainloop()
    elif sys.argv[1]=="find":
        print(find(db," ".join(sys.argv[2:])))
    elif sys.argv[1]=="today":
        print(brief(db))
    elif sys.argv[1]=="add":
        print(capture(db,sys.stdin.read()),"saved")
    db.close()
