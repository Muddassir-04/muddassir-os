"""Local evidence lookup. No model or network dependency."""
import re
import privacy
from collections import Counter
from math import log

GROUPS = (
    "blocked blocker blockers stuck stalled failing broken",
    "done completed complete built finished implemented deployed",
    "learned learnt studied learning practiced",
    "plan planned plans pending intention tomorrow",
    "idea ideas proposal proposed",
    "latency runtime speed delay duration milliseconds",
    "retrieval rag retrieve passages",
    "workflow workflows automation automate orchestration",
    "alerts alert alarms alarm",
    "benchmark evaluation evaluate metrics",
    "linkedin branding posts carousel",
    "embedding embeddings vectors vector",
)
ALIASES={word:group.split()[0] for group in GROUPS for word in group.split()}
STOP=set("how why are where were is was will has have did do can could the on in at for and of an to we my me with that what which from about show notes note most recent last latest this it many any".split())


def words(text):
    normalized=re.sub(r"false[ -]+positives?|false[ -]+alarms?", "falsepositive",text.lower())
    return {ALIASES.get(t,t) for t in re.findall(r"[a-z0-9]{2,}",normalized) if t not in STOP}


def lookup(db,question):
    import vault
    if vault.restricted(question):
        return "Remove restricted content from the question."
    matches=vault.find(db,question)
    original=note_lookup(db,question)
    if not matches:
        return original
    return "Reviewed memories\n\n"+"\n\n".join(m.cite() for m in matches)+"\n\n"+original


def note_lookup(db,question):
    import vault
    if privacy.BLOCK.search(question):
        return "Remove restricted content from the question."
    query=words(question)
    if not query:
        return "Enter a topic or a status such as blocked."
    docs=[]
    freq=Counter()
    for i,date,kind,text in db.execute("SELECT rowid,stamp,kind,note FROM notes ORDER BY stamp DESC,rowid DESC"):
        if vault.restricted(text) or kind not in ("done","plan","learned","blocked","idea","note"):
            continue
        keys=words(text)|{kind}
        docs.append((i,date,kind,text,keys))
        freq.update(keys)
    statuses=query & {"done","plan","learned","blocked","idea"}
    topics=query-statuses
    ranked=[]
    for i,date,kind,text,keys in docs:
        if statuses and kind not in statuses:
            continue
        if topics and not topics.intersection(keys):
            continue
        score=sum(1+log((1+len(docs))/(1+freq[t])) for t in topics & keys)
        ranked.append((score,date,i,kind,text))
    if not ranked:
        return "No supporting notes found. Try a project name or a different keyword."
    entries=[f"[{i}] {date}   {kind.upper()}\n{text}" for _,date,i,kind,text in sorted(ranked,reverse=True)[:8]]
    return f"Offline memory  /  {len(entries)} of {len(ranked)} matches  /  Original notes"+chr(10)*2+(chr(10)*2).join(entries)
