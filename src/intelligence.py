"""Personal intelligence from approved records. No cached copies or model calls."""
from datetime import timedelta
import re
import patterns
import vault


def line(m):
    return f"[M{m.id}] {m.project} · {m.kind} · {m.observed or 'date unknown'}\n    {m.body}"


def snapshot(db, day):
    rows = [m for m in vault.records(db) if m.state != "Dropped"]
    end = day.isoformat()
    start = (day - timedelta(days=6)).isoformat()
    prior = (day - timedelta(days=13)).isoformat()
    progress = [m for m in rows if m.kind in ("Lesson", "Achievement")]
    week = [m for m in progress if start <= m.observed <= end]
    previous = [m for m in progress if prior <= m.observed < start]
    weekly = [f"{start} to {end} · IST",
              "Reviewed entries by source date. Undated entries are excluded."]
    for kind in ("Achievement", "Lesson"):
        n = sum(m.kind == kind for m in week)
        before = sum(m.kind == kind for m in previous)
        weekly.append(f"{kind}s   {n} this week   /   {before} previous 7 days")
    weekly.extend(line(m) for m in sorted(week, key=lambda m:m.observed, reverse=True))
    pending = sorted((m for m in rows if m.state == "Open"),
                     key=lambda m:(m.due or "9999-12-31", m.kind != "Blocker", m.id))
    tasks = []
    for m in pending:
        label = "No deadline" if not m.due else (
            "Overdue" if m.due < end else "Today" if m.due == end else "Upcoming")
        tasks.append(f"{label}  {m.due}\n{line(m)}")
    skills, gaps = [], []
    issues = [m for m in rows if m.kind == "Question" or
              (m.kind == "Blocker" and m.state == "Open")]
    for topic, (terms, experiment) in patterns.TOPICS.items():
        match = re.compile(r"\b(?:" + terms + r")\b", re.I)
        examples = [line(m) for m in progress if match.search(m.body)]
        if examples:
            skills.append(f"{topic} · {len(examples)} learning records\n" + "\n".join(examples))
        groups = {}
        for m in issues:
            if match.search(m.body):
                groups.setdefault(m.project.casefold(), []).append(m)
        for group in groups.values():
            unique = {re.sub(r"[\W_]+", " ", m.body.casefold()).strip() for m in group}
            label = "Recurring theme" if len(unique) > 1 else "Question to check"
            gaps.append(f"{label} · {topic}\nTry this if still relevant — {experiment}\n" +
                        "\n".join(map(line, group)))
    ideas = [line(m) + "\nWhat changed, how did you verify it, and what would you try next?"
             for m in week if m.kind == "Achievement"]
    return {
        "Week": weekly,
        "Open work": tasks or ["No open tasks or blockers in reviewed memory."],
        "Skills": ["Keyword matches across all dates. These show practice, not proficiency."] +
                  (skills or ["No matching lessons or achievements yet."]),
        "Experiments": gaps or ["No matching questions or open blockers yet."],
        "LinkedIn": ["Private prompts only. Check accuracy and remove sensitive details before drafting."] +
                    (ideas or ["No dated achievements in the last seven days."])
    }


def show(app, db):
    import tkinter as tk
    from tkinter import ttk
    from tkinter.scrolledtext import ScrolledText
    import dashboard as ui
    win = tk.Toplevel(app, bg=ui.BG)
    win.title("Personal Intelligence")
    win.geometry("790x550")
    head = tk.Frame(win, bg=ui.BG)
    head.pack(fill="x", padx=16, pady=12)
    ui.label(head, "Personal Intelligence", 18, ui.INK).pack(side="left")
    tabs = ttk.Notebook(win)
    tabs.pack(fill="both", expand=True, padx=16, pady=(0,12))
    views = {}

    def refresh():
        for name, blocks in snapshot(db, vault.today()).items():
            if name not in views:
                box = ScrolledText(tabs, wrap="word", bg=ui.PANEL, fg=ui.INK,
                                   font=("Segoe UI", 11), padx=18, pady=16, relief="flat")
                tabs.add(box.frame, text=name)
                views[name] = box
                box.tag_configure("ref", foreground=ui.TEAL, underline=True)
                def visit(event, field=box):
                    pos = field.index(f"@{event.x},{event.y}")
                    ref = field.get(pos+" linestart", pos+" lineend").split("]")[0][1:]
                    if re.fullmatch(r"M\d+", ref):
                        app.open_center()
                        app.review_center.seek_record(ref)
                        app.review_center.lift()
                box.tag_bind("ref", "<Button-1>", visit)
            box = views[name]
            box.configure(state="normal")
            box.delete("1.0", "end")
            for block in blocks:
                for part in block.splitlines():
                    ref = re.match(r"\[M\d+\]", part)
                    if ref:
                        box.insert("end", ref.group(), "ref")
                        part = part[ref.end():]
                    box.insert("end", part + "\n")
                box.insert("end", "\n")
            box.configure(state="disabled")
    ui.button(head, "Refresh", refresh).pack(side="right")
    import graph
    ui.button(head, "Knowledge graph", lambda:graph.show(app,db)).pack(side="right", padx=6)
    refresh()
    return win
