"""Reviewed personal memories. All reads and writes use the caller's local SQLite handle."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import re
import sqlite3
import unicodedata
import privacy

IST = timezone(timedelta(hours=5, minutes=30))
PROVIDERS = ("ChatGPT", "Claude", "Gemini", "Grok")
KINDS = ("Task", "Blocker", "Decision", "Lesson", "Idea", "Preference", "Achievement", "Question")
ACTIONS = ("Task", "Blocker")
EXCLUDE = re.compile(r"(?i)\b(mail|emails?|e-mail|smtp|imap|inbox|workplace|employer|corporate|client|proprietary|organization|organisation|business only|restricted|nda|passphrase|auth|login)\b|www\.|://|\\|[a-z]:/|[0-9a-f]{24,}|(?:\d[\s().+-]*){9}")


def today():
    return datetime.now(IST).date()


def clean(value):
    return " ".join(unicodedata.normalize("NFKC", value).split())


def restricted(value):
    text=clean(value)
    return bool(privacy.BLOCK.search(text) or EXCLUDE.search(text)
                or any(unicodedata.category(ch) in ("Cf","Cs") for ch in text))


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS reviewed_memory(
        id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, origin TEXT NOT NULL,
        observed TEXT NOT NULL, saved TEXT NOT NULL, project TEXT NOT NULL COLLATE NOCASE,
        kind TEXT NOT NULL, body TEXT NOT NULL COLLATE NOCASE, due TEXT NOT NULL,
        state TEXT NOT NULL, detail TEXT NOT NULL, updated TEXT NOT NULL,
        UNIQUE(source,origin,project,kind,body))""")


@dataclass(frozen=True)
class Item:
    id:int
    source:str
    origin:str
    observed:str
    saved:str
    project:str
    kind:str
    body:str
    due:str
    state:str
    detail:str
    updated:str

    def cite(self):
        when = self.observed or "source date unknown"
        where = self.source + (" #"+self.origin if self.origin else "")
        due = " / due "+self.due if self.due else ""
        return (f"[M{self.id}] {self.project} · {self.kind} · {self.state}{due}\n"
                f"{self.body}\n{where} · {when} · saved {self.saved}"
                + ("\nContext: "+self.detail if self.detail else ""))


def records(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='reviewed_memory'").fetchone():
        return []
    return [Item(*r) for r in db.execute("SELECT * FROM reviewed_memory ORDER BY updated DESC,id DESC")
            if not restricted(" ".join((r[5],r[7],r[10])))]


def save(db, *, source, body, kind, project, approved=False, observed="", origin="",
         due="", detail="", state=None, existing=None, day=None):
    if approved is not True:
        raise ValueError("Confirm the reviewed personal memory before saving.")
    day=day or today()
    body,project,detail=map(clean,(body,project,detail))
    if not body or not project or len(project)>60 or len(body)>500 or len(detail)>300:
        raise ValueError("Use a project (1–60 characters), summary (1–500) and optional context (up to 300).")
    if restricted(" ".join((body,project,detail))):
        raise ValueError("Remove restricted, identifying or organizational details.")
    if source not in (*PROVIDERS,"Manual","Note") or kind not in KINDS:
        raise ValueError("Choose a supported source and type.")
    if source=="Note":
        if not re.fullmatch(r"[1-9]\d{0,17}",origin):
            raise ValueError("Missing source note.")
        note=db.execute("SELECT stamp,note FROM notes WHERE rowid=?",(origin,)).fetchone()
        if not note or note[0]!=observed or restricted(note[1]):
            raise ValueError("Source note unavailable.")
    elif origin:
        raise ValueError("Unexpected source ID.")
    if observed and (date.fromisoformat(observed)>day or date.fromisoformat(observed).isoformat()!=observed):
        raise ValueError("Source date must be YYYY-MM-DD and cannot be in the future.")
    if due and (kind not in ACTIONS or date.fromisoformat(due).isoformat()!=due):
        raise ValueError("Due dates belong only to tasks and blockers. Use YYYY-MM-DD.")
    states=("Open","Resolved","Dropped") if kind in ACTIONS else ("Reviewed",)
    state=state or states[0]
    if state not in states:
        raise ValueError("Invalid review state.")
    with db:
        if existing:
            if existing not in records(db):
                raise ValueError("Record changed. Reopen it before saving.")
            changed=db.execute("""UPDATE reviewed_memory SET project=?,kind=?,body=?,due=?,state=?,detail=?,updated=?
                WHERE id=? AND source=? AND origin=? AND observed=? AND updated=?""",
                (project,kind,body,due,state,detail,day.isoformat(),existing.id,source,origin,observed,existing.updated))
            if changed.rowcount!=1:
                raise ValueError("Record changed. Reopen it before saving.")
            return existing.id
        return db.execute("""INSERT INTO reviewed_memory
           (source,origin,observed,saved,project,kind,body,due,state,detail,updated)
           VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
           (source,origin,observed,day.isoformat(),project,kind,body,due,state,detail,day.isoformat())).lastrowid


def forget(db,item):
    with db:
        db.execute("DELETE FROM reviewed_memory WHERE id=?",(item.id,))


def find(db,question):
    from recall import words
    if restricted(question):
        return []
    if re.fullmatch(r"\s*\[?[Mm]\d+\]?\s*",question):
        return [i for i in records(db) if i.id==int(re.search(r"\d+",question)[0])]
    keys=words(question)
    aliases={"plan":"task","blocked":"blocker","learned":"lesson","done":"achievement"}
    kinds={aliases[k] for k in keys if k in aliases}
    topics=keys-set(aliases)
    matches=[]
    for item in records(db):
        if kinds and item.kind.lower() not in kinds:
            continue
        score=len(topics & words(" ".join((item.project,item.body,item.detail,item.source,item.kind,item.state))))
        if score or (kinds and not topics):
            matches.append((score,item))
    return [item for _,item in sorted(matches,key=lambda m:-m[0])[:6]]


def focus(db,day):
    items=[m for m in records(db) if m.saved<=day.isoformat()]
    active=[m for m in items if m.state=="Open" and m.kind in ACTIONS]
    if not active:
        return ""
    today = day.isoformat()
    tomorrow = (day + timedelta(days=1)).isoformat()
    stale = (day - timedelta(days=7)).isoformat()

    def rank(m):
        tier = (0 if m.due and m.due <= today else 1 if m.due == tomorrow
                else 2 if m.kind == "Blocker" else 3 if m.updated <= stale else 4)
        return tier, m.due or "9999-12-31", m.updated, m.id

    active.sort(key=rank)
    parts = ["Today's priorities  /  reviewed commitments"]
    for index, item in enumerate(active[:3], 1):
        reason = ("Overdue" if item.due and item.due < today else
                  "Due today" if item.due == today else
                  "Due tomorrow" if item.due == tomorrow else
                  "Explicit open blocker" if item.kind == "Blocker" else
                  "Review due" if item.updated <= stale else "Next open task")
        if item.updated <= stale:
            reason += f" · last edited {item.updated}"
        step = ("Reproduce the obstacle with one small example." if item.kind == "Blocker"
                else "Define one result you can verify.")
        if item.updated <= stale:
            step = "Check whether this is still active before scheduling work."
        parts.append(f"{index}. {reason}\n{item.cite()}\n{step}")
    if len(active) > 3:
        parts.append(f"{len(active)-3} more open. See Intelligence → Open work.")
    related = [i for i in items if i.project.casefold() == active[0].project.casefold()
               and i.state == "Reviewed" and i.kind in ("Decision","Lesson","Preference","Achievement")]
    if related:
        parts.append("Context for priority 1\n" + related[0].cite())
    return "\n\n".join(parts)
