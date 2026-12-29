"""Reviewed opportunities and paired synthetic checks. No external actions."""
import re
import vault
import workflow

PLANS = {
    "AI orchestration": ("Add a workflow completion check", "Verify expected outputs", "Small", "Mock tool replies"),
    "ML evaluation": ("Compare classification thresholds", "Check labels and critical misses", "Small", "Labeled scores"),
    "Retrieval": ("Test a citation checker", "Check grounding and abstentions", "Medium", "Fictional passages"),
    "Python and APIs": ("Prototype input validation", "Check expected responses on edge cases", "Small", "Local test fixture"),
    "Model development": ("Compare a baseline and one feature change", "Check held-out predictions", "Medium", "Synthetic train and test split")
}


def discover(db):
    from intelligence import TRACKS
    groups = {}
    for m in vault.records(db):
        if m.state not in ("Open","Reviewed") or m.kind not in ("Question","Blocker","Idea"):
            continue
        for topic, (pattern, _) in TRACKS.items():
            if re.search(r"\b(?:"+pattern+r")\b",m.body,re.I):
                group = groups.setdefault((m.project.casefold(),topic),{})
                group.setdefault(re.sub(r"[\W_]+"," ",m.body.casefold()).strip(),m)
    cards = []
    for (_, topic), group in groups.items():
        if len(group)<2:
            continue
        evidence = list(group.values())
        title, check, effort, requirement = PLANS[topic]
        problem = f"{evidence[0].project} / {title}"
        metric = f"{check} on the same 10 fictional cases before and after. Target at least one more pass and zero new critical misses."
        refs = ", ".join(f"M{m.id}" for m in evidence[:3])
        note = f"{len(group)} distinct entries · {refs}\nEstimated effort — {effort} · Requires {requirement}\nPotential benefit — fewer failed cases. Actual impact unknown."
        if not vault.restricted(problem):
            cards.append((len(group),problem,metric,note))
    return sorted(cards,key=lambda c:(-c[0],c[1]))


def propose(db, card, approved=False):
    if approved is not True or card not in discover(db):
        raise ValueError("Refresh and confirm the current evidence.")
    workflow.setup(db)
    if db.execute("SELECT 1 FROM opportunities WHERE problem=?",(card[1],)).fetchone():
        return False
    return bool(workflow.promote(db,str(vault.today()),card[1],card[2]))


def record(db, row, before, after, misses):
    if any(type(x) is not int or not 0<=x<=10 for x in (before,after,misses)) or misses>10-after:
        raise ValueError("Use counts from 0 to 10. New critical misses cannot exceed failed cases.")
    if row[4]!="Testing":
        raise ValueError("Start testing first.")
    result = "Target met" if after>before and not misses else "Target missed"
    summary = f"{result} · {before}/10 to {after}/10 · {misses} new critical misses"
    with db:
        if not db.execute("UPDATE opportunities SET state='Reviewed', metric=? WHERE id=? AND metric=? AND state='Testing'",
                          (row[3]+"\n"+summary,row[0],row[3])).rowcount:
            raise ValueError("Stage changed. Refresh first.")
    return summary


def show(app,db):
    import tkinter as tk
    from tkinter import ttk,messagebox
    from tkinter.scrolledtext import ScrolledText
    win = tk.Toplevel(app)
    win.title("Project opportunities")
    win.geometry("780x530")
    pick = ttk.Combobox(win,state="readonly")
    pick.pack(fill="x",padx=14,pady=12)
    details = ScrolledText(win,wrap="word",height=12,font=("Segoe UI",11),padx=12,pady=10)
    details.pack(fill="both",expand=True,padx=14)
    form = ttk.Frame(win)
    form.pack(pady=8)
    fields = []
    for label in ("Baseline passes","Trial passes","New critical misses"):
        ttk.Label(form,text=label).pack(side="left")
        field = ttk.Entry(form,width=4)
        field.pack(side="left",padx=7)
        fields.append(field)
    bar = ttk.Frame(win)
    bar.pack(pady=10)
    choices = []

    def select(event=None):
        for field in fields:
            field.delete(0,"end")
        mode, item = choices[pick.current()] if choices else ("",None)
        text = "No opportunities yet. Review two distinct questions, ideas or blockers about one skill in the same project."
        if mode=="New":
            text = "\n\n".join(item[1:])+"\n\nCheck the M numbers in Memory before saving. Only the project title and test plan are copied."
        elif item:
            text = f"{item[4]} · {item[1]}\n\n{item[2]}\n\n{item[3]}"
        details.configure(state="normal")
        details.delete("1.0","end")
        details.insert("end",text)
        details.configure(state="disabled")
        for b,state in buttons:
            b.configure(state="normal" if mode==state else "disabled")

    def refresh(focus=None):
        choices.clear()
        rows = []
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='opportunities'").fetchone():
            rows = [r for r in db.execute("SELECT id,day,problem,metric,state FROM opportunities ORDER BY id DESC")
                    if "on the same 10 fictional cases before and after." in r[3] and not vault.restricted(r[2])]
        choices.extend(("New",c) for c in discover(db) if not any(r[2]==c[1] for r in rows))
        choices.extend((r[4],r) for r in rows)
        pick.configure(values=[mode+" / "+item[1 if mode=="New" else 2] for mode,item in choices])
        pick.set("")
        if choices:
            pick.current(next((i for i,(_,r) in enumerate(choices) if focus==r[2]),0))
        select()

    def act():
        mode,item = choices[pick.current()]
        try:
            if mode=="New":
                if not messagebox.askyesno("Confirm proposal","Save this personal project and test plan locally?",parent=win,default="no"):
                    return
                if not propose(db,item,True):
                    raise ValueError("Already tracked. Refresh first.")
                refresh(item[1])
                return
            if mode=="Proposed":
                with db:
                    db.execute("UPDATE opportunities SET state='Testing' WHERE id=? AND state='Proposed'",(item[0],))
            elif mode=="Testing":
                if not all(f.get().strip().isdigit() for f in fields):
                    raise ValueError("Enter all three counts.")
                record(db,item,*(int(f.get()) for f in fields))
            refresh(item[2])
        except ValueError as error:
            messagebox.showerror("Check proposal",str(error),parent=win)
    buttons = []
    for label,mode in (("Save proposal","New"),("Start testing","Proposed"),("Save result","Testing")):
        b = ttk.Button(bar,text=label,command=act)
        b.pack(side="left",padx=4)
        buttons.append((b,mode))
    ttk.Button(bar,text="Refresh",command=refresh).pack(side="left")
    pick.bind("<<ComboboxSelected>>",select)
    refresh()
    return win
