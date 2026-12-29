"""Bounded, user-role-only parsers. No extraction to disk, network or database writes."""
from dataclasses import dataclass
from datetime import datetime
import json
import re
import zipfile
import vault
import memory
import organizer

LIMIT=16*1024*1024
MAX_ROWS=200


@dataclass(frozen=True)
class Proposal:
    source:str
    observed:str
    kind:str
    excerpt:str
    topics:str
    origin:str=""


def stamp(value):
    try:
        if isinstance(value,(int,float)) and not isinstance(value,bool):
            parsed=datetime.fromtimestamp(value/1000 if value>10**11 else value,vault.IST)
        elif isinstance(value,str):
            parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
            if parsed.tzinfo:
                parsed=parsed.astimezone(vault.IST)
        else:
            return ""
        return parsed.date().isoformat() if parsed.date()<=vault.today() else ""
    except (OSError,ValueError,OverflowError):
        return ""


def messages(node,provider,depth=0):
    if depth>25:
        return
    if isinstance(node,list):
        for item in node:
            yield from messages(item,provider,depth+1)
    if not isinstance(node,dict):
        return
    author=node.get("author")
    roles=[node[k] for k in ("role","sender") if k in node]
    if isinstance(author,dict) and "role" in author:
        roles.append(author["role"])
    elif isinstance(author,str):
        roles.append(author)
    when=stamp(next((node[k] for k in ("create_time","created_at","createTime","time","timestamp") if k in node),None))
    if roles:
        if not all(isinstance(r,str) and r.lower() in ("user","human") for r in roles):
            return
        text=node.get("text") or node.get("content") or node.get("message")
        if isinstance(text,dict):
            text=text.get("parts")
        if isinstance(text,list):
            text=" ".join(v if isinstance(v,str) else v["text"] for v in text
                if isinstance(v,str) or (isinstance(v,dict) and v.get("type")=="text" and isinstance(v.get("text"),str)))
        if isinstance(text,str):
            yield when,text
        return
    if provider=="Gemini" and isinstance(node.get("title"),str) and node["title"].startswith("Prompted "):
        if "Gemini" in str(node.get("header","")) or "Gemini" in node.get("products",[]):
            yield when,node["title"][9:]
        return
    for name in ("conversations","messages","chat_messages","message","responses","response","chatMessages"):
        if name in node:
            yield from messages(node[name],provider,depth+1)
    if isinstance(node.get("mapping"),dict):
        for item in node["mapping"].values():
            yield from messages(item,provider,depth+1)


def blobs(path,provider):
    path=vault.privacy.local_path(path)
    if path.stat().st_size>LIMIT:
        raise ValueError("Choose a smaller export (16 MiB maximum).")
    if path.suffix.lower()==".json":
        yield path.read_bytes()
        return
    if path.suffix.lower()!=".zip":
        raise ValueError("Choose a JSON file or ZIP.")
    with zipfile.ZipFile(path) as z:
        if len(z.infolist())>1000:
            raise ValueError("Too many archive members.")
        remaining=LIMIT
        for item in z.infolist():
            if not re.search(r"(^|/)(conversations(?:-\d+)?|myactivity|messages|chat_messages)\.json$",item.filename,re.I):
                continue
            if provider=="Gemini" and "gemini" not in item.filename.lower():
                continue
            if item.file_size>remaining or item.flag_bits&1:
                raise ValueError("Oversized or encrypted archive.")
            with z.open(item) as f:
                raw=f.read(remaining+1)
            remaining-=len(raw)
            if remaining<0:
                raise ValueError("Too much data.")
            yield raw


def proposal(source,when,text,origin="",kind=None):
    excerpt=vault.clean(text)
    if not excerpt or len(excerpt)>2000 or vault.restricted(excerpt):
        return None
    topics=", ".join(k for k,r in zip(memory.TOPICS,memory.PATTERNS) if re.search(r,excerpt,re.I))
    if kind in (None,"note"):
        kind=organizer.label(excerpt)
    suggested={"plan":"Task","blocked":"Blocker","learned":"Lesson","idea":"Idea","done":"Achievement"}.get(kind)
    if not suggested:
        if "?" in excerpt:
            suggested="Question"
        elif re.match(r"(?i)^(?:i |we )?(?:decided|chose|selected)\b",excerpt):
            suggested="Decision"
        elif re.match(r"(?i)^i prefer\b",excerpt):
            suggested="Preference"
        else:
            suggested="Idea"
    return Proposal(source,when,suggested,excerpt,topics or "general",origin)


def candidates(provider, when, text):
    # Reject the entire message before splitting. Never rescue a fragment of a blocked prompt.
    whole = proposal(provider, when, text)
    if not whole:
        return []
    lines = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", row).strip()
             for row in text.splitlines() if row.strip()]
    if 1 < len(lines) <= 12 and all(re.match(
            r"(?i)^(?:i |we |tomorrow\b|idea\b|what if\b|learned\b|decided\b|completed\b)", row)
            for row in lines):
        parts = [proposal(provider, when, row) for row in lines]
        if all(parts):
            return parts
    return [whole]


def key(item):
    return item.source, item.observed, vault.clean(item.excerpt).casefold()


def merge(queue, items):
    combined = list(queue)
    seen = {key(item) for item in queue}
    for item in items:
        if key(item) not in seen:
            if len(combined) >= MAX_ROWS:
                raise ValueError("Review the current queue first.")
            combined.append(item)
            seen.add(key(item))
    return combined


def preview(path,provider):
    if provider not in vault.PROVIDERS:
        raise ValueError("Unknown provider.")
    proposals=[]
    seen=set()
    skipped=0
    for blob in blobs(path,provider):
        for when,text in messages(json.loads(blob.decode("utf-8-sig")),provider):
            parts = candidates(provider, when, text)
            if not parts:
                skipped += 1
            for p in parts:
                identity = key(p)
                if identity in seen:
                    skipped += 1
                    continue
                if len(proposals)>=MAX_ROWS:
                    raise ValueError("Over 200 candidates. Choose a smaller personal export.")
                seen.add(identity)
                proposals.append(p)
    return proposals,skipped


def health(db, queue):
    saved = vault.records(db)
    signals = {}
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='signals'").fetchone():
        signals = dict(db.execute("SELECT provider,MAX(seen) FROM signals GROUP BY provider"))
    lines = ["Local history only. Live connection status is unknown."]
    for source in vault.PROVIDERS:
        date = signals.get(source)
        last = date if isinstance(date,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",date) else "none"
        pending = sum(p.source == source for p in queue)
        count = sum(m.source == source for m in saved)
        lines.append(f"{source}   /   {pending} pending   /   {count} reviewed\nLast browser topic date — {last}")
    return "\n\n".join(lines)
