"""Read-only routing advice for manually recorded, synthetic trials."""
import math
from statistics import median
import orchestration as engine


def advise(db, study, priority, verified=(False,False)):
    if priority not in engine.PRIORITIES:
        raise ValueError("Choose a comparison priority.")
    cases = engine.cases(db,study)
    names = (study.baseline,study.candidate)
    guide = engine.GUIDES[study.category]
    lines = [f"#{study.id} · {study.category} / {study.goal}",
             f"Pass rule — {study.criterion}",f"{len(cases)} paired examples · {priority}"]
    choices = []
    critical = False
    for i, name in enumerate(names):
        col = 2+4*i
        passed = sum(r[col]=="Pass" for r in cases)
        misses = sum(r[col]=="Critical miss" for r in cases)
        critical |= bool(misses)
        allowed = verified[i] is True
        label = "local use confirmed by reviewer" if allowed else "local use unconfirmed"
        if not cases:
            lines.append(f"{name} · {label}")
            continue
        metrics = (median(r[col+1] for r in cases),math.fsum(r[col+2] for r in cases),
                   sum(r[col+3] for r in cases))
        lines.append(f"{name} · {label}\n{passed} passes · {misses} critical misses · "
                     f"{metrics[0]:g}s median · USD {metrics[1]:g} total · {metrics[2]} edits")
        if allowed and passed==len(cases):
            choices.append((metrics[engine.PRIORITIES.index(priority)],name))
    choices.sort()
    if critical:
        decision = "Hold. Investigate critical misses on either side."
    elif len(cases)<3:
        decision = "Insufficient evidence. Record at least three paired cases."
    elif not choices:
        decision = "Hold. No confirmed local option passed every case."
    elif len(choices)==2 and math.isclose(choices[0][0],choices[1][0]):
        decision = "Tie. Try a harder example before selecting a tool."
    else:
        why = "only eligible option" if len(choices)==1 else f"best on {priority.lower()} among eligible options"
        decision = f"Suggested for a new test — {choices[0][1]} ({why})."
    lines.insert(1,decision)
    lines.extend(["Reusable manual workflow", "1. Prepare · "+guide[1],
                  f"2. First pass · {study.baseline}. "+guide[2],
                  f"3. Independent alternative · {study.candidate}. Keep inputs identical.",
                  "4. Human review · "+guide[3]+" Stop on critical misses.",
                  "Planning only. Use fictional inputs. No model is enabled or verified by this screen."])
    return "\n\n".join(lines)


def show(parent,db,current=None):
    import tkinter as tk
    from tkinter import ttk
    from tkinter.scrolledtext import ScrolledText
    win=tk.Toplevel(parent)
    win.title("Tool advisor · offline")
    win.geometry("780x575")
    studies=engine.studies(db)
    if not studies:
        ttk.Label(win,text="Create a comparison first. The advisor uses your saved paired trials.").pack(pady=24)
        return win
    bar=ttk.Frame(win)
    bar.pack(fill="x",padx=12,pady=12)
    menu=ttk.Combobox(bar,state="readonly",values=[f"#{s.id} / {s.category} / {s.goal}" for s in studies])
    menu.pack(side="left",fill="x",expand=True)
    priority=ttk.Combobox(bar,state="readonly",values=engine.PRIORITIES,width=16)
    priority.pack(side="right",padx=6)
    ttk.Label(win,text="Only check approaches independently verified to run locally without sending data. Checks reset on study change.").pack()
    flags=[tk.BooleanVar(win) for _ in range(2)]
    box=ScrolledText(win,wrap="word",font=("Segoe UI",11),padx=12,pady=12)
    def render(event=None):
        box.configure(state="normal")
        box.delete("1.0","end")
        box.insert("1.0",advise(db,studies[menu.current()],priority.get(),tuple(v.get() for v in flags)))
        box.configure(state="disabled")
        box.yview_moveto(0)
    checks=[ttk.Checkbutton(win,variable=v,command=render) for v in flags]
    for button in checks:
        button.pack(anchor="w",padx=16)
    box.pack(fill="both",expand=True,padx=12,pady=8)
    def select(event=None):
        study=studies[menu.current()]
        for flag,button,name in zip(flags,checks,(study.baseline,study.candidate)):
            flag.set(False)
            button.configure(text=name)
        priority.set(study.priority)
        render()
    menu.bind("<<ComboboxSelected>>",select)
    priority.bind("<<ComboboxSelected>>",render)
    menu.current(studies.index(current) if current in studies else 0)
    select()
    return win
