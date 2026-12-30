"""Desktop workflow for manual, fictional tool comparisons."""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
import dashboard as ui
import orchestration as engine
import vault


def open_center(app,db):
    old=getattr(app,"comparisons",None)
    if old and old.winfo_exists():
        old.deiconify()
        old.lift()
        return old
    engine.setup(db)
    w=tk.Toplevel(app,bg=ui.BG)
    app.comparisons=w
    w.title("AI Orchestration Command Center")
    w.geometry("1000x655")
    w.minsize(840,560)
    ui.label(w,"Compare approaches",17,ui.INK).pack(anchor="w",padx=16,pady=(12,0))
    ui.label(w,"Synthetic results only. No tool calls, model inference or publishing.",10,ui.TEAL).pack(anchor="w",padx=16)
    top=tk.Frame(w,bg=ui.BG)
    top.pack(fill="x",padx=16,pady=8)
    menu=ttk.Combobox(top,state="readonly",width=36)
    menu.pack(side="left",expand=True,fill="x")
    status=ui.label(w,"",9,ui.TEAL)
    status.pack(side="bottom",anchor="w",padx=16,pady=8)
    form=tk.Frame(w,bg=ui.PANEL,width=385)
    form.pack(side="left",fill="y",padx=(16,8))
    output=ui.editor(w,10)
    output.pack(side="right",fill="both",expand=True,padx=(0,16))
    state={"studies":[],"current":None}

    def show(text):
        output.config(state="normal")
        output.delete("1.0","end")
        output.insert("1.0",text)
        output.config(state="disabled")

    def clear():
        for child in form.winfo_children():
            child.destroy()
        status.config(text="")

    def field(label,options=None):
        ui.label(form,label,9).pack(anchor="w",padx=12,pady=(5,0))
        box=(ttk.Combobox(form,values=options,state="readonly",width=38)
             if options else ttk.Entry(form,width=40))
        box.pack(fill="x",padx=12,pady=2)
        return box

    def guarded(action):
        try:
            action()
        except sqlite3.IntegrityError:
            status.config(text="Duplicate case or decision. The existing record was preserved.")
        except ValueError as e:
            status.config(text=str(e))
        except sqlite3.Error:
            status.config(text="Database unavailable. No result confirmed.")

    def action(parent,title,fn,primary=False):
        return ui.button(parent,title,lambda:guarded(fn),primary)

    def new():
        clear()
        menu.set("")
        state["current"]=None
        ui.label(form,"Design a comparison",13,ui.INK).pack(anchor="w",padx=12,pady=6)
        category=field("Task type",tuple(engine.GUIDES))
        goal=field("Goal or project")
        baseline=field("A   /   Baseline")
        candidate=field("B   /   Alternative tool or method")
        rule=field("Pass rule for both approaches")
        priority=field("Tie-breaker",engine.PRIORITIES)
        priority.current(0)
        def guide(event=None):
            name,*steps=engine.GUIDES[category.get()]
            if not baseline.get() or baseline.get() in [g[0] for g in engine.GUIDES.values()]:
                baseline.delete(0,"end")
                baseline.insert(0,name)
            show("Suggested test design\n\n"+"\n\n".join(steps)+
                 "\n\nExample pass rule\nThe answer cites the correct passage or declines when no passage exists."
                 "\n\nStart with a simple baseline. Enter measured results manually, using fictional cases.")
        category.bind("<<ComboboxSelected>>",guide)
        category.current(0)
        guide()
        def create():
            engine.create(db,goal.get(),category.get(),baseline.get(),candidate.get(),rule.get(),priority.get())
            load()
        action(form,"Create comparison",create,True).pack(pady=12)

    def choose(event=None):
        index=menu.current()
        if index<0:
            return
        clear()
        s=state["studies"][index]
        state["current"]=s
        ui.label(form,"Record a paired case",13,ui.INK).pack(anchor="w",padx=12,pady=6)
        example=field("Unique case label")
        grid=tk.Frame(form,bg=ui.PANEL)
        grid.pack(padx=12,pady=8,fill="x")
        boxes=[]
        for col,name in enumerate((s.baseline,s.candidate),1):
            ui.label(grid,("A" if col==1 else "B")+" · "+name[:12],9,ui.TEAL).grid(row=0,column=col)
            values=[]
            for row,label in enumerate(("Outcome","Seconds","USD cost","Edits"),1):
                if col==1:
                    ui.label(grid,label,9).grid(row=row,column=0,sticky="w")
                box=(ttk.Combobox(grid,values=engine.OUTCOMES,state="readonly",width=13)
                     if row==1 else ttk.Entry(grid,width=14))
                box.grid(row=row,column=col,padx=3,pady=5)
                values.append(box)
            boxes.append(values)
        ui.label(form,"Use 0 for no cost or no edits.",9).pack(anchor="w",padx=12)
        def save():
            engine.record(db,s.id,example.get(),*[tuple(v.get() for v in row) for row in boxes])
            choose()
            status.config(text="Saved both measurements. Review the evidence on the right.")
        action(form,"Save paired case",save,True).pack(pady=8)
        def decide():
            if not engine.cases(db,s):
                return status.config(text="Record evidence before adding a decision.")
            from tkinter import simpledialog
            text=simpledialog.askstring("Decision","What did you decide and why? Use only fictional material.",parent=w)
            if not text:
                return
            project=s.goal[:60]
            evidence=f"Comparison #{s.id} · {s.baseline} vs {s.candidate} · {len(engine.cases(db,s))} cases at review"
            if messagebox.askyesno("Review personal memory",f"Save a private decision for {project}?\n\n{text}\n\n{evidence}",parent=w,default="no"):
                number=vault.save(db,source="Manual",kind="Decision",approved=True,body=text,
                                  project=project,detail=evidence,observed=vault.today().isoformat())
                status.config(text=f"Saved M{number}. No actions taken on your behalf.")
                app.refresh_visible_brief()
        action(form,"Review decision for Memory",decide).pack(pady=2)
        show(engine.report(db,s))

    def load():
        state["studies"]=engine.studies(db)
        menu["values"]=[f"#{s.id}   {s.goal}" for s in state["studies"]]
        if state["studies"]:
            menu.current(0)
            choose()
        else:
            new()

    def view(fn):
        s=state["current"]
        if s:
            show(fn(s))
        else:
            status.config(text="Create or select a comparison first.")
    def example():
        demo=tk.Toplevel(w,bg=ui.BG)
        demo.title("Fictional example · no saved data")
        demo.geometry("610x530")
        box=ui.editor(demo,14)
        box.pack(fill="both",expand=True,padx=12,pady=12)
        box.insert("1.0",engine.demonstration())
        box.configure(state="disabled")
    import advisor
    action(top,"Advisor",lambda:advisor.show(w,db,state["current"])).pack(side="right",padx=3)
    action(top,"Example",example).pack(side="right")
    menu.bind("<<ComboboxSelected>>",choose)
    for title,fn in (("New",new),("Plan",lambda:view(engine.plan)),
                     ("Results",lambda:view(lambda s:engine.report(db,s)))):
        action(top,title,fn).pack(side="left",padx=3)
    load()
    return w
