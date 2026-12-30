"""Offline editorial planner. Only topic names and evidence IDs inform prompts."""
import re
from datetime import date, timedelta
import vault
from intelligence import TRACKS

HOOKS = {
    "AI orchestration":"What if a workflow says it succeeded but produces nothing?",
    "ML evaluation":"Would you trust a higher score if it hid a costly mistake?",
    "Retrieval":"Can an answer cite a real passage and still be wrong?",
    "Python and APIs":"Which input would you test before the happy path?",
    "Model development":"Can a simpler baseline beat the model you spent a week tuning?"
}
FORMATS = {
    "Story":"Describe the surprise, the test you ran and what changed your mind.",
    "Carousel":"Four slides — hook, fictional example, before and after, takeaway.",
    "Infographic":"Draw a two-column comparison. Label the sample size and one limitation."
}


def suggestions(db, day):
    start = (day-timedelta(days=13)).isoformat()
    end = (day+timedelta(days=13)).isoformat()
    used = [r[0].split(" / ")[0] for r in db.execute(
        "SELECT topic FROM os_drafts WHERE day BETWEEN ? AND ? AND day<>?",(start,end,str(day)))]
    rows = vault.records(db)
    result = {}
    for topic,(terms,_) in TRACKS.items():
        refs = [f"M{m.id}" for m in rows if m.kind in ("Lesson","Achievement") and m.state=="Reviewed"
                and re.search(r"\b(?:"+terms+r")\b",m.body,re.I)]
        result[topic] = refs[:3],topic in used
    return dict(sorted(result.items(),key=lambda x:(x[1][1],not x[1][0])))


def save(db, stamp, topic, style, text, original, approved):
    if approved is not True:
        raise ValueError("Review the wording and confirm personal use.")
    if date.fromisoformat(stamp).isoformat()!=stamp or topic not in HOOKS or style not in FORMATS:
        raise ValueError("Check the date, topic and format.")
    text=text.strip()
    if not 1<=len(text)<=3000 or vault.restricted(text):
        raise ValueError("Use 1–3000 characters without restricted details.")
    for day,body in db.execute("SELECT day,body FROM os_drafts WHERE day<>?",(stamp,)):
        if vault.clean(body).casefold()==vault.clean(text).casefold():
            raise ValueError("Identical wording already exists on "+day)
    with db:
        label=topic+" / "+style
        if original is None:
            changed=db.execute("INSERT OR IGNORE INTO os_drafts VALUES(?,?,?)",(stamp,label,text))
        else:
            changed=db.execute("UPDATE os_drafts SET topic=?,body=? WHERE day=? AND topic=? AND body=?",
                               (label,text,stamp,*original))
        if not changed.rowcount:
            raise ValueError("Date already used or draft changed. Load the date again.")


def planner(parent,db,refresh):
    import tkinter as tk
    from tkinter import ttk,messagebox
    from tkinter.scrolledtext import ScrolledText
    w=tk.Toplevel(parent)
    w.title("Editorial planner · private drafts only")
    w.geometry("750x520")
    bar=ttk.Frame(w)
    bar.pack(fill="x",padx=12,pady=12)
    stamp=ttk.Combobox(bar,width=14,values=[r[0] for r in db.execute("SELECT day FROM os_drafts ORDER BY day DESC")])
    stamp.set(str(vault.today()))
    stamp.pack(side="left")
    topic=ttk.Combobox(bar,state="readonly",width=22)
    style=ttk.Combobox(bar,state="readonly",values=list(FORMATS),width=15)
    hint=ttk.Label(w,wraplength=680,justify="left")
    hint.pack(anchor="w",padx=14)
    body=ScrolledText(w,font=("Segoe UI",11),wrap="word",height=10)
    body.pack(fill="both",expand=True,padx=12,pady=10)
    consent=tk.BooleanVar(w,False)
    ttk.Checkbutton(w,text="I checked facts, privacy and wording. Save locally only.",variable=consent).pack()
    original=None
    loaded=""
    options={}

    def explain(event=None):
        consent.set(False)
        refs,repeat=options[topic.get()]
        hint.configure(text=("Similar topic within 13 days. Consider another angle.\n" if repeat else "")+
            ("Private evidence — "+", ".join(refs) if refs else "Fictional prompt · no matching evidence")+
            "\nSuggested hook — "+HOOKS[topic.get()]+"\n"+FORMATS[style.get()])

    def load():
        nonlocal original,loaded,options
        try:
            day=date.fromisoformat(stamp.get())
            choices=suggestions(db,day)
        except (ValueError,OverflowError):
            return messagebox.showerror("Date","Use YYYY-MM-DD.",parent=w)
        if body.get("1.0","end-1c") != (original[1] if original else "") and not messagebox.askyesno("Reload","Discard unsaved edits?",parent=w,default="no"):
            return
        options=choices
        loaded=str(day)
        stamp.set(loaded)
        original=db.execute("SELECT topic,body FROM os_drafts WHERE day=?",(loaded,)).fetchone()
        parts=original[0].split(" / ") if original else []
        topic.configure(values=list(options))
        topic.set(parts[0] if parts and parts[0] in options else next(iter(options)))
        style.set(parts[1] if len(parts)>1 and parts[1] in FORMATS else "Story")
        body.delete("1.0","end")
        if original:
            body.insert("1.0",original[1])
        body.edit_modified(False)
        explain()

    def commit():
        try:
            if stamp.get()!=loaded:
                raise ValueError("Load the selected date first.")
            save(db,loaded,topic.get(),style.get(),body.get("1.0","end"),original,consent.get())
        except ValueError as error:
            return messagebox.showerror("Draft check",str(error),parent=w)
        w.destroy()
        refresh()

    def edited(event):
        if body.edit_modified():
            consent.set(False)
            body.edit_modified(False)
    body.bind("<<Modified>>",edited)
    ttk.Button(bar,text="Load date",command=load).pack(side="left",padx=5)
    for field in (topic,style):
        field.pack(side="left",padx=5)
        field.bind("<<ComboboxSelected>>",explain)
    ttk.Button(w,text="Save private draft",command=commit).pack(pady=10)
    load()
    return w
