"""Read-only briefing from dated notes. No model, chat tags or new tables."""
from datetime import timedelta
import privacy, vault
from recall import words

KINDS = {"done", "learned", "plan", "blocked", "idea", "note"}
SKIP = KINDS | set("today yesterday tomorrow next week try compare check improve need want use work test testing start finish still".split())


def daily(db, day):
    cutoff = (day - timedelta(days=6)).isoformat()
    rows = db.execute(
        "SELECT rowid,stamp,kind,note FROM notes WHERE stamp BETWEEN ? AND ? "
        "ORDER BY stamp DESC,rowid DESC",
        ((day - timedelta(days=29)).isoformat(), day.isoformat()))
    reviewed=vault.records(db)
    linked={m.origin for m in reviewed if m.source=="Note"}
    notes = [(i,d,k,s) for i,d,k,s in rows if str(i) not in linked and k in KINDS and not vault.restricted(s)]
    recent = [r for r in notes if r[1] >= cutoff]
    title = f"Daily briefing   /   {day} IST"
    priority=vault.focus(db,day)
    if priority:
        title+="\n\n"+priority
    elif reviewed:
        title+="\n\nNo open reviewed tasks or blockers."
    if not recent and reviewed:
        if not priority:
            latest=next((i for i in reviewed if i.saved<=day.isoformat()),None)
            if latest:
                title+="\n\nLatest reviewed memory\n"+latest.cite()
        return title
    if not recent:
        return title + "\n\nNo eligible notes in the last seven days. Add a plan or a lesson to begin."

    def cite(row):
        i,d,k,s = row
        return f"[{i}] {d}   {k.upper()}   {s}"

    parts = [title]
    actions = [r for r in recent if r[2] in ("blocked","plan")]
    focus = (actions or recent)[0]
    prompt = {
        "blocked":"Is this blocker still active? Record the smallest failing case.",
        "plan":"Is this plan still relevant? Choose one measurable result.",
        "done":"What evidence would let you reproduce this result?",
        "learned":"Try applying this lesson to one new example.",
        "idea":"What small test could disprove this idea?",
        "note":"Does this observation need a follow-up?"
    }[focus[2]]
    parts.append(("Recent unlinked note\n"+cite(focus)) if priority else ("Suggested follow-up\n"+cite(focus)+"\n"+prompt))
    keys = words(focus[3]) - SKIP
    related = []
    for row in notes:
        if row[0] == focus[0]:
            continue
        other = words(row[3]) - SKIP
        overlap = keys & other
        if overlap:
            related.append((len(overlap)/len(keys | other),row))
    shown = {focus[0]}
    if related:
        related.sort(key=lambda pair:pair[0], reverse=True)
        shown.update(row[0] for _,row in related[:3])
        parts.append("Related notes by keyword or synonym • last 30 days\n"+
                     "\n".join(cite(row) for _,row in related[:3]))
    for heading, kinds in (("Plans and blockers to revisit",("plan","blocked")),
                           ("Recorded work and learning",("done","learned"))):
        items = [cite(r) for r in recent if r[2] in kinds and r[0] not in shown]
        if items:
            parts.append(heading+" • last seven days\n"+"\n".join(items[:4]))
    return "\n\n".join(parts)


def evening(db,day):
    stamp=day.isoformat()
    tomorrow=(day+timedelta(days=1)).isoformat()
    items=[m for m in vault.records(db) if m.saved<=stamp]
    rows=[(i,k,t) for i,k,t in db.execute(
        "SELECT rowid,kind,note FROM notes WHERE stamp=? ORDER BY rowid DESC",(stamp,))
        if k in KINDS and not vault.restricted(t)]
    linked={m.origin for m in items if m.source=="Note"}
    parts=[f"Evening review   /   {stamp} IST"]
    def section(title,lines):
        if lines:
            parts.append(title+"\n"+"\n".join(lines))
    def entries(*kinds):
        return [f"[{i}] {k.upper()}   {text}" for i,k,text in rows if k in kinds]
    work=entries("done")
    section("Recorded as completed today",work)
    if not work:
        parts.append("No completed work recorded in today's notes.")
    section("Learning and observations",entries("learned","idea","note"))
    section("Unreviewed plans and blockers · check in Memory → From notes",
            [f"[{i}] {k.upper()}   {t}" for i,k,t in rows
             if k in ("plan","blocked") and str(i) not in linked])
    section("Memories saved today · source dates may differ",
            [m.cite() for m in items if m.saved==stamp and m.state=="Reviewed"])
    section("Closed items updated today · status changes only",
            [m.cite() for m in items if m.updated==stamp and m.state in ("Resolved","Dropped")])
    pending=[m for m in items if m.kind in vault.ACTIONS and m.state=="Open"]
    pending.sort(key=lambda m:(m.due or "9999-12-31",m.kind!="Blocker",m.id))
    section("Still open · due today or earlier",[m.cite() for m in pending if m.due and m.due<=stamp])
    section("Due tomorrow · "+tomorrow,[m.cite() for m in pending if m.due==tomorrow])
    section("Later or unscheduled",[m.cite() for m in pending if not m.due or m.due>tomorrow])
    if pending:
        parts.append("Select an M number to change its status or deadline. Open items stay visible without changing their dates.")
    else:
        parts.append("No open reviewed commitments. What would make tomorrow productive?")
    return "\n\n".join(parts)


def period(now):
    local=now.astimezone(vault.IST)
    return local.date(), "Evening" if (local.hour,local.minute)>=(17,35) else "Morning"


def render(db,now,view="Briefing"):
    day,automatic=period(now)
    selected=automatic if view=="Briefing" else view
    import patterns
    base = evening(db,day) if selected=="Evening" else daily(db,day).replace("Daily briefing","Morning plan",1)
    shared = patterns.report(db, brief=True)
    return "\n\n".join(filter(None, (base, practice(db, day), shared)))


def practice(db, day):
    """Suggest one experiment from recent reviewed evidence without creating a task."""
    import re
    from patterns import TOPICS
    cutoff = (day - timedelta(days=29)).isoformat()
    groups = {}
    for item in vault.records(db):
        if item.state not in ("Open", "Reviewed") or item.kind not in ("Question", "Blocker", "Lesson"):
            continue
        when = item.observed or item.saved
        if not cutoff <= when <= day.isoformat() or item.saved > day.isoformat():
            continue
        for topic, (terms, _) in TOPICS.items():
            if re.search(r"\b(?:" + terms + r")\b", item.body, re.I):
                key = item.project.casefold(), topic
                groups.setdefault(key, []).append(item)
    options = []
    for (_, topic), entries in groups.items():
        issues = [m for m in entries if m.kind != "Lesson"]
        distinct = {}
        for m in issues:
            distinct.setdefault(re.sub(r"[\W_]+", " ", m.body.casefold()).strip(), m)
        evidence = list(distinct.values())[:2] or entries[:1]
        project = len(evidence) == 2
        label = "Possible project" if project else "Practice suggestion"
        reason = ("Two distinct questions or blockers mention this topic." if project else
                  "Check whether this question or blocker still applies." if issues else
                  "Apply a recent lesson to a fresh example.")
        refs = "\n".join(f"[M{m.id}] {m.kind} · {m.body}" for m in evidence)
        title = f"{label}  /  {evidence[0].project} · {topic}"
        text = f"{title}\n{reason}\n{refs}\n{TOPICS[topic][1]}"
        options.append((not project, not issues, -evidence[0].id, text))
    return min(options)[-1] if options else ""
