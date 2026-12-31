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
    import cockpit,workflow,dashboard as ui
    import chief
    chief.setup(db)
    import vault, memory_center
    vault.setup(db)
    today=lambda:dt.datetime.now(IST).date()
    nav,main=ui.shell(app,db,today)
    import command_center
    heading=tk.Frame(main,bg=ui.BG)
    heading.pack(fill="x")
    ui.label(heading,"Daily desk",20,ui.INK).pack(side="left")
    ui.button(heading,"AI Orchestration",lambda:command_center.open_center(app,db)).pack(side="right")
    import intelligence
    ui.button(heading,"Intelligence",lambda:intelligence.show(app,db)).pack(side="right",padx=5)
    ui.label(main,"Synthetic only   /   No email   /   Models off",9,ui.TEAL).pack(anchor="w",pady=(0,8))
    capture_panel=tk.Frame(main,bg=ui.PANEL)
    capture_panel.pack(fill="x",pady=(0,8))
    strip=tk.Frame(capture_panel,bg=ui.PANEL)
    strip.pack(fill="x",padx=10,pady=(6,0))
    counter=ui.label(strip,"",9,ui.BLUE)
    counter.pack(side="right")
    ui.label(strip,"QUICK NOTE     One thought per line",9).pack(side="left")
    entry=ui.editor(capture_panel,3)
    entry.pack(fill="x")
    bar=tk.Frame(capture_panel,bg=ui.PANEL)
    bar.pack(fill="x",padx=8,pady=(0,6))
    def count_lines(event=None):
        n=sum(bool(line.strip()) for line in entry.get("1.0","end").splitlines())
        counter.config(text=f"{n} line{'s' if n!=1 else ''}   /   Ctrl+Enter to save")
        entry.edit_modified(False)
    entry.bind("<<Modified>>",count_lines)
    count_lines()
    cockpit.attach(app,db,nav)
    def side(text,fn):
        ui.nav_button(nav,text,fn)
    import briefing
    active_view="Briefing"
    def refresh_brief():
        run(active_view if active_view in ("Briefing","Morning","Evening") else "Briefing")
    def open_center(provider=None):
        return memory_center.open_center(app,db,refresh_brief,provider)
    app.open_center=open_center
    side("Memory",open_center)
    side("Chat topics",lambda:memory.panel(app,db,SECRET))
    side("Daily review",lambda:workflow.panel(app,db,today().isoformat(),SECRET))
    side("Activity",lambda:run("Activity"))
    output=ui.editor(main,6)
    output.pack(fill="both",expand=True,pady=(6,0))
    def show(s):
        import re
        def follow(ref):
            w=app.open_center()
            if w:
                w.seek_record(ref)
        app.refresh_activity()
        output.configure(state="normal")
        output.delete("1.0","end")
        output.insert("end",s)
        output.tag_add("heading","1.0","1.end")
        output.yview_moveto(0)
        for match in re.finditer(r"\[(M\d+)\]",s):
            key=match.group(1)
            output.tag_add(key,f"1.0+{match.start()}c",f"1.0+{match.end()}c")
            output.tag_configure(key,foreground=ui.TEAL,underline=True)
            output.tag_bind(key,"<Button-1>",lambda event,k=key:follow(k))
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
    ai=ui.button(bar,"Organize",lambda:analyze(entry.get("1.0","end").strip()))
    ai.pack(side="left",padx=2)
    ui.button(bar,"Save notes",lambda:run("Save notes"),True).pack(side="left",before=ai)
    ui.button(bar,"Find related",lambda:run("Find related")).pack(side="left",padx=2)
    entry.bind("<Control-Return>",lambda event:(run("Save notes"),"break")[1])
    app.bind("<Control-l>",lambda event:(entry.focus_set(),"break")[1])
    tabs={}
    def highlight(mode):
        for title,button in tabs.items():
            selected=title==mode
            button.configure(bg=ui.BLUE if selected else ui.PANEL,fg=ui.BG if selected else ui.INK)

    def run(mode):
        nonlocal active_view
        active_view=mode
        highlight(mode)
        s = entry.get("1.0","end").strip()
        try:
            if mode=="Save notes":
                if not s:
                    return show("Write a note first. Use Ctrl+L to focus the editor.")
                count = capture(db,s)
                entry.delete("1.0","end")
                show(f"{count} new entries saved. Same-day duplicates skipped.\n\n"+brief(db))
            elif mode=="Find related":
                import recall
                show(recall.lookup(db,s))
            elif mode=="Activity":
                app.refresh_activity()
                show(app.activity_summary)
            elif mode in ("Briefing","Morning","Evening"):
                show(briefing.render(db,dt.datetime.now(IST),mode))
            elif mode=="History":
                show("\n\n".join(brief(db,d) for d, in db.execute("SELECT DISTINCT stamp FROM notes ORDER BY stamp DESC")) or "No saved entries.")
            else:
                show(brief(db))
        except (ValueError,sqlite3.Error) as exc:
            show(str(exc))
    switcher=tk.Frame(main,bg=ui.BG)
    switcher.pack(fill="x",before=output.frame,pady=(0,2))
    for name in ("Briefing","Today","History","Morning","Evening"):
        button=ui.button(switcher,name,lambda m=name:run(m))
        button.configure(padx=7,pady=4)
        button.pack(side="left",padx=(0,4))
        tabs[name]=button
    output.tag_configure("heading",foreground=ui.BLUE,font=("Segoe UI",12,"bold"),spacing3=6)
    boundary=briefing.period(dt.datetime.now(IST))
    def tick():
        nonlocal boundary
        current=briefing.period(dt.datetime.now(IST))
        if current!=boundary:
            boundary=current
            if active_view=="Briefing":
                run("Briefing")
        app.brief_timer=app.after(30000,tick)
    def stop_timers(event):
        if event.widget is app:
            for timer in (app.poll_timer,app.review_timer,app.brief_timer):
                app.after_cancel(timer)
    app.refresh_visible_brief=lambda:run(active_view) if active_view in ("Briefing","Morning","Evening") else None
    tick()
    app.bind("<Destroy>",stop_timers,add="+")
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
