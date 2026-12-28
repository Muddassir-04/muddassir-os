"""Read-only briefing from dated notes. No model, chat tags or new tables."""
from datetime import timedelta
import privacy
from recall import words

KINDS = {"done", "learned", "plan", "blocked", "idea", "note"}
SKIP = KINDS | set("today yesterday tomorrow next week try compare check improve need want use work test testing start finish still".split())


def daily(db, day):
    cutoff = (day - timedelta(days=6)).isoformat()
    rows = db.execute(
        "SELECT rowid,stamp,kind,note FROM notes WHERE stamp BETWEEN ? AND ? "
        "ORDER BY stamp DESC,rowid DESC",
        ((day - timedelta(days=29)).isoformat(), day.isoformat()))
    notes = [(i,d,k,s) for i,d,k,s in rows if k in KINDS and not privacy.BLOCK.search(s)]
    recent = [r for r in notes if r[1] >= cutoff]
    title = f"Daily briefing   /   {day} IST"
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
    parts.append("Suggested follow-up\n"+cite(focus)+"\n"+prompt)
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
