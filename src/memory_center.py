"""Review queue and lifecycle controls for the desktop lab."""
from pathlib import Path
import re, datetime
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import dashboard as ui
import inbox
import vault


def open_center(app,db,refresh,provider=None):
    vault.setup(db)
    previous=getattr(app,"review_center",None)
    if previous and previous.winfo_exists():
        previous.lift()
        return
    w=tk.Toplevel(app)
    app.review_center=w
    w.title("Memory  /  Personal review")
    w.geometry("990x670")
    w.minsize(870,585)
    w.configure(bg=ui.BG)
    header=tk.Frame(w,bg=ui.BG)
    header.pack(fill="x",padx=16,pady=10)
    ui.label(header,"Memory",16,ui.INK).pack(side="left")
    src=ttk.Combobox(header,values=vault.PROVIDERS,state="readonly",width=10)
    src.set(provider or "ChatGPT")
    ui.label(w,"Personal material only. No work data or email. Reviewed summaries are stored locally in plaintext.",10,ui.TEAL).pack(anchor="w",padx=16)
    status=tk.StringVar(value="Select an item or start a new memory.")
    tk.Label(w,textvariable=status,fg=ui.TEAL,bg=ui.BG,anchor="w",wraplength=780).pack(side="bottom",fill="x",padx=16,pady=8)
    left=tk.Frame(w,bg=ui.BG,width=305)
    left.pack(side="left",fill="y",padx=16,pady=10)
    right=tk.Frame(w,bg=ui.BG)
    right.pack(side="left",fill="both",expand=True,padx=(0,16),pady=10)
    title=ui.label(left,"Saved memories",12,ui.INK)
    title.pack(anchor="w")
    search=tk.StringVar()
    tk.Entry(left,textvariable=search,bg=ui.PANEL,fg=ui.INK,insertbackground=ui.TEAL,font=("Segoe UI",11)).pack(fill="x",pady=6)
    ui.label(left,"Filter by project, source or M number",9).pack(anchor="w")
    listing=tk.Listbox(left,width=38,exportselection=False,activestyle="none",font=("Segoe UI",10),
        bg=ui.PANEL,fg=ui.INK,selectbackground=ui.TEAL,selectforeground=ui.BG,bd=0)
    listing.pack(fill="both",expand=True,pady=6)
    meta=ui.label(right,"New personal memory",11,ui.TEAL)
    meta.pack(fill="x")
    evidence=ui.editor(right,4)
    evidence.pack(fill="x",pady=5)
    evidence.configure(state="disabled")
    form=tk.Frame(right,bg=ui.BG)
    form.pack(fill="x")
    fields={}
    for j,(name,choices) in enumerate((("Project",None),("Type",vault.KINDS),("Due YYYY-MM-DD",None),("State",("Open","Resolved","Dropped","Reviewed")))):
        row,col=divmod(j,2)
        form.columnconfigure(col,weight=1)
        ui.label(form,name).grid(row=2*row,column=col,sticky="w")
        field=(ttk.Combobox(form,values=choices,state="readonly",width=16) if choices else ttk.Entry(form,width=16))
        field.grid(row=2*row+1,column=col,sticky="ew",padx=(0,8),pady=(0,4))
        fields[name]=field
    project,kind,due,state=fields.values()
    ui.label(right,"Reviewed summary  /  up to 500 characters").pack(anchor="w")
    body=ui.editor(right,2)
    body.pack(fill="x",pady=3)
    ui.label(right,"Why it matters or next step  /  optional").pack(anchor="w")
    detail=ui.editor(right,2)
    detail.pack(fill="x",pady=3)
    consent=tk.BooleanVar()
    tk.Checkbutton(right,text="Personal only. I verified this summary, type and status.",variable=consent,
        bg=ui.BG,fg=ui.INK,selectcolor=ui.PANEL,activebackground=ui.BG,activeforeground=ui.TEAL).pack(anchor="w")
    commands=tk.Frame(right,bg=ui.BG)
    commands.pack(fill="x")
    current=None
    mode="Saved memories"
    rows=[]
    visible=[]

    def type_changed(event=None):
        active=kind.get() in vault.ACTIONS
        due.configure(state="normal")
        if not active:
            due.delete(0,"end")
            due.configure(state="disabled")
        state.configure(values=("Open","Resolved","Dropped") if active else ("Reviewed",))
        state.set("Open" if active else "Reviewed")
        consent.set(False)
    kind.bind("<<ComboboxSelected>>",type_changed)

    def select(item):
        nonlocal current
        current=item
        old=isinstance(item,vault.Item)
        draft=isinstance(item,inbox.Proposal)
        source=item.source if item else "Manual"
        observed=item.observed if item else vault.today().isoformat()
        meta.config(text=(f"M{item.id}  /  " if old else "")+source+"  /  "+(observed or "source date unknown"))
        evidence.config(state="normal")
        evidence.delete("1.0","end")
        hint="Enter a short personal memory. Choose Task or Blocker to set a due date."
        if old:
            hint=item.cite()
        if draft:
            hint=f"Suggested topics: {item.topics}\n{item.excerpt}"
        evidence.insert("1.0",hint)
        evidence.config(state="disabled")
        project.delete(0,"end")
        project.insert(0,item.project if old else "")
        kind.set(item.kind if item else "Task")
        type_changed()
        due.delete(0,"end")
        if old:
            state.set(item.state)
            if item.due:
                due.insert(0,item.due)
        if draft and item.observed and item.kind in vault.ACTIONS and re.match(r"(?i)^tomorrow\b",item.excerpt):
            due.insert(0,(vault.date.fromisoformat(item.observed)+datetime.timedelta(days=1)).isoformat())
        for box,value in ((body,item.body if old else item.excerpt if draft and source=="Note" else ""),
                          (detail,item.detail if old else "")):
            box.delete("1.0","end")
            box.insert("1.0",value)
        remove.config(text="Delete memory" if old else "Dismiss",state="normal" if item else "disabled")
        save_button.config(text="Update memory" if old else "Approve & save")
        consent.set(False)

    def fill(*args):
        listing.delete(0,"end")
        visible.clear()
        query=search.get().strip().casefold()
        for item in rows:
            old=isinstance(item,vault.Item)
            line=(f"M{item.id}  {item.project} / {item.kind} / {item.state}" if old else
                  f"{item.source} / {item.kind} / {item.excerpt[:44]}")
            if old and re.fullmatch(r"m\d+",query) and query!=f"m{item.id}":
                continue
            if query in (item.cite() if old else line+" "+item.topics+" "+item.excerpt).casefold():
                visible.append(item)
                listing.insert("end",line)
        title.config(text=f"{mode} ({len(visible)})")
    search.trace_add("write",fill)

    def switch(name,items):
        nonlocal mode,rows
        mode,rows=name,list(items)
        search.set("")
        select(None)
        if visible:
            listing.selection_set(0)
            select(visible[0])
        status.set("Select an item to review. Unsaved edits are discarded when switching items.")

    def saved():
        switch("Saved memories",vault.records(db))

    def notes():
        candidates=[]
        linked={m.origin for m in vault.records(db) if m.source=="Note"}
        for i,day,k,text in db.execute("SELECT rowid,stamp,kind,note FROM notes ORDER BY rowid DESC"):
            if str(i) not in linked:
                candidate=inbox.proposal("Note",day,text,str(i),k)
                if candidate:
                    candidates.append(candidate)
            if len(candidates)==200:
                break
        switch("Recent unlinked notes",candidates)

    queue = []

    def show_queue():
        switch("Review queue", queue)
        status.set("Session only. Closing Memory clears pending items. Summarize each item in your own words.")

    def health():
        messagebox.showinfo("Capture history", inbox.health(db, queue), parent=w)

    tools = tk.Frame(left, bg=ui.BG)
    tools.pack(fill="x", before=listing)
    ui.button(tools,"Queue",show_queue).pack(side="left")
    ui.button(tools,"Capture history",health).pack(side="left", padx=4)

    def load_file():
        if not messagebox.askyesno("Personal export only",
            "Confirm this is a personal chat export with no organizational or email content. "
            "Only open a small local JSON or ZIP. You will review individual items before saving.",
            parent=w,default="no"):
            return
        path=filedialog.askopenfilename(parent=w,filetypes=[("Personal chat exports","*.json *.zip")])
        if not path:
            return
        try:
            items,skipped=inbox.preview(Path(path),src.get())
        except Exception:
            status.set("Cannot preview. Check the provider, format, local path and 16 MiB / 200 candidate limits.")
            return
        try:
            combined = inbox.merge(queue, items)
        except ValueError:
            return status.set("Queue limit is 200. Review pending items first. Nothing added.")
        added = len(combined) - len(queue)
        if not added:
            return status.set("No new candidates. Check the provider, format or existing queue. Nothing saved.")
        queue[:] = combined
        if mode == "Review queue" and isinstance(current,inbox.Proposal):
            rows[:] = queue
            fill()
        else:
            show_queue()
        status.set(f"{added} added to queue. {skipped+len(items)-added} duplicate or filtered. Nothing saved. Write your own summary.")

    def remove_candidate():
        if current in queue:
            queue.remove(current)
        switch(mode,[item for item in rows if item!=current])

    def choose(event):
        if listing.curselection() and visible[listing.curselection()[0]]!=current:
            select(visible[listing.curselection()[0]])
    listing.bind("<<ListboxSelect>>",choose)

    def discard():
        if isinstance(current,vault.Item):
            if not messagebox.askyesno("Delete memory","Remove this memory? Original notes, other copies and exports remain.",parent=w,default="no"):
                return
            vault.forget(db,current)
            saved()
            refresh()
            status.set("Memory deleted. Original source retained.")
        elif current:
            remove_candidate()
            status.set("Dismissed from this preview. No source changes.")

    def outline():
        if not isinstance(current,inbox.Proposal) or current.source not in vault.PROVIDERS:
            return status.set("Select a personal import candidate first.")
        if body.get("1.0","end").strip():
            return status.set("Clear the summary first. Your edits were preserved.")
        if current.topics=="general":
            return status.set("No supported topic found. Write a short personal summary.")
        import memory
        names=", ".join(memory.insights.NAMES[k] for k in current.topics.split(", "))
        body.insert("1.0","Revisit "+names+" from "+current.source)
        kind.set("Task")
        type_changed()
        status.set("Topic-only follow-up suggested. Check the project and wording before approval.")

    def save():
        existing=current if isinstance(current,vault.Item) else None
        try:
            reviewed=body.get("1.0","end").strip()
            if isinstance(current,inbox.Proposal) and current.source in vault.PROVIDERS and vault.clean(reviewed)==current.excerpt:
                raise ValueError("Summarize in your own words instead of copying the entire message.")
            number=vault.save(db,source=current.source if current else "Manual",
                origin=current.origin if current else "",observed=current.observed if current else vault.today().isoformat(),
                body=reviewed,project=project.get(),kind=kind.get(),state=state.get(),
                due=due.get().strip(),detail=detail.get("1.0","end"),approved=consent.get(),existing=existing)
        except sqlite3.IntegrityError:
            return status.set("This source, project, type and summary are already saved.")
        except ValueError as error:
            return status.set(str(error) if "isoformat" not in str(error) else "Use a valid date in YYYY-MM-DD format.")
        except sqlite3.Error:
            return status.set("Database unavailable. Your draft is still here.")
        if current and not existing:
            remove_candidate()
        else:
            saved()
        refresh()
        status.set(f"Saved M{number}. Briefing refreshed. Search by M number in Saved.")

    save_button=ui.button(commands,"Approve & save",save,True)
    save_button.pack(side="left")
    ui.button(commands,"Suggest follow-up",outline).pack(side="left",padx=4)
    remove=ui.button(commands,"Dismiss",discard)
    remove.pack(side="right")
    for text,fn in (("New",lambda:select(None)),("Saved",saved),("From notes",notes)):
        ui.button(header,text,fn).pack(side="left",padx=4)
    def show_patterns():
        import patterns
        from tkinter.scrolledtext import ScrolledText
        panel = tk.Toplevel(w)
        panel.title("Shared topics / Reviewed memory")
        output = ScrolledText(panel, wrap="word", width=78, height=24, padx=16, pady=12)
        output.pack(fill="both", expand=True)
        output.insert("1.0", patterns.report(db))
        output.configure(state="disabled")
    ui.button(header,"Shared topics",show_patterns).pack(side="left",padx=4)
    ui.button(header,"Preview export",load_file).pack(side="right")
    src.pack(side="right",padx=6)
    saved()
    def seek_record(ref):
        saved()
        search.set(ref)
        if visible:
            listing.selection_set(0)
            select(visible[0])
        else:
            select(None)
            status.set("Record no longer available.")
    w.seek_record=seek_record
    if provider:
        w.after(120,load_file)
    return w
