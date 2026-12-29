"""Local topic-to-project graph. Rebuild from reviewed rows on every refresh."""
import re
from collections import defaultdict
import patterns
import vault


def index(db):
    topics = defaultdict(list)
    for m in vault.records(db):
        if m.state == "Dropped":
            continue
        for name, (words, _) in patterns.TOPICS.items():
            hit = re.search(r"\b(?:" + words + r")\b", m.body, re.I)
            if hit:
                topics[name].append((m, hit.group()))
    for rows in topics.values():
        rows.sort(key=lambda pair: (pair[0].observed or "9999-12-31", pair[0].id))
    def rank(name):
        rows = topics[name]
        return -len({m.project.casefold() for m, _ in rows}), -len(rows), name
    return {name:topics[name] for name in sorted(topics, key=rank)}


def show(app, db):
    import tkinter as tk
    from tkinter import ttk
    from tkinter.scrolledtext import ScrolledText
    import dashboard as ui
    win = tk.Toplevel(app, bg=ui.BG)
    win.title("Knowledge graph")
    win.geometry("950x590")
    win.minsize(740,430)
    bar = tk.Frame(win, bg=ui.BG)
    bar.pack(fill="x", padx=16, pady=12)
    ui.label(bar, "Knowledge graph", 17, ui.INK).pack(side="left")
    choice = ttk.Combobox(bar, state="readonly", width=18)
    choice.pack(side="left", padx=14)
    caption = ui.label(win, "", 10, ui.TEAL)
    caption.pack(anchor="w", padx=16)
    main = tk.Frame(win, bg=ui.BG)
    main.pack(fill="both", expand=True, padx=16, pady=12)
    chart = tk.Canvas(main, width=338, bg=ui.PANEL, highlightthickness=0)
    chart.pack(side="left", fill="y")
    scroll = ttk.Scrollbar(main, command=chart.yview)
    scroll.pack(side="left", fill="y")
    chart.configure(yscrollcommand=scroll.set)
    timeline = ScrolledText(main, wrap="word", bg=ui.PANEL, fg=ui.INK, relief="flat",
                            font=("Segoe UI",11), padx=16, pady=14)
    timeline.pack(side="left", fill="both", expand=True, padx=(10,0))
    timeline.tag_configure("title", foreground=ui.BLUE, font=("Segoe UI",12,"bold"))
    timeline.tag_configure("link", foreground=ui.TEAL, underline=True)
    data = {}

    def visit(event):
        pos = timeline.index(f"@{event.x},{event.y}")
        ref = timeline.get(pos+" linestart", pos+" lineend").split("]")[0][1:]
        if re.fullmatch(r"M\d+", ref):
            app.open_center()
            app.review_center.seek_record(ref)
            app.review_center.lift()
    timeline.tag_bind("link", "<Button-1>", visit)

    def draw(selected=None):
        topic = choice.get()
        rows = data.get(topic, [])
        groups = defaultdict(list)
        for m, term in rows:
            groups[m.project.casefold()].append(m)
        chart.delete("all")
        timeline.configure(state="normal")
        timeline.delete("1.0","end")
        caption.configure(text=f"{len(groups)} projects · {len(rows)} memories    /    Keyword matches only. Select a project or a memory ID.")
        if not rows:
            timeline.insert("end","No matching reviewed memories yet.\n\nTopics — " + ", ".join(patterns.TOPICS))
            timeline.configure(state="disabled")
            return

        def node(y, label, key, active):
            tag = f"node{y}"
            color = ui.TEAL if active else ui.BLUE
            chart.create_rectangle(54,y,322,y+52,fill=ui.BG,outline=color,tags=tag)
            chart.create_text(65,y+26,text=label,anchor="w",fill=color,
                              font=("Segoe UI",10,"bold"),tags=tag)
            chart.tag_bind(tag,"<Button-1>",lambda event:draw(key))

        node(12, topic+"   /   All projects", None, selected is None)
        chart.create_line(54,38,26,38,26,106+68*(len(groups)-1),fill=ui.BLUE,width=2)
        for i,(key,items) in enumerate(groups.items()):
            y = 80+i*68
            chart.create_line(26,y+26,54,y+26,arrow="last",fill=ui.BLUE)
            name = items[0].project
            short = name if len(name)<=24 else name[:21]+"..."
            node(y,f"{short}\n{len(items)} records",key,key==selected)
        chart.configure(scrollregion=chart.bbox("all"))
        title = groups[selected][0].project if selected else "All projects"
        timeline.insert("end",title+" · source timeline\n\n","title")
        for m, term in rows:
            if selected and m.project.casefold()!=selected:
                continue
            timeline.insert("end",f"[M{m.id}]","link")
            timeline.insert("end",f"  {m.observed or 'Undated'} · {m.kind} · {m.state}\n"
                            f"{m.project} / {m.source} / matched “{term}”\n{m.body}\n\n")
        timeline.configure(state="disabled")
        timeline.yview_moveto(0)

    def refresh():
        previous = choice.get()
        data.clear()
        data.update(index(db))
        choice.configure(values=list(data))
        choice.set(previous if previous in data else next(iter(data),""))
        draw()
        chart.yview_moveto(0)
    choice.bind("<<ComboboxSelected>>",lambda event: (draw(),chart.yview_moveto(0)))
    ui.button(bar,"Refresh",refresh).pack(side="right")
    refresh()
    return win
