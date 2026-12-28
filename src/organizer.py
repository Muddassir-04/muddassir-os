"""Reviewable offline labels. No device, model, network or database access."""
import re
from privacy import BLOCK

def label(line):
    s=line.casefold().replace("’","'")
    if re.search(r"\?|\b(if|would|might|maybe|suppose|never|didn't|haven't|not yet|could have)\b",s):
        return "note"
    if re.search(r"\b(blocked|stuck|struggling|not working|keeps failing|cannot|can't)\b",s):
        return "blocked"
    if re.search(r"\b(not|wasn't|couldn't|failed to)\b",s):
        return "note"
    if re.match(r"^(idea\b|what if\b|we could\b)",s):
        return "idea"
    start=r"^(?:today[ ,]+)?(?:i |we )?"
    if re.match(start+r"(?:plan to|will|need to|want to|tomorrow|intend to)\b|^i'll\b",s):
        return "plan"
    if re.search(r"\b(tomorrow|will|plan to|next week)\b",s):
        return "note"
    if re.match(start+r"(?:built|completed|finished|fixed|tested|deployed|implemented|created)\b",s):
        return "done"
    if re.match(start+r"(?:learned|learnt|studied|practiced)\b",s):
        return "learned"
    return "note"

def suggest(text):
    if not text.strip() or len(text)>2500:
        raise ValueError("Enter 1 to 2500 characters.")
    if BLOCK.search(text):
        raise ValueError("Remove restricted text first.")
    lines=[]
    for raw in text.splitlines():
        if not raw.strip():
            continue
        if re.match(r"^(done|learned|plan|blocked|idea|note)\s*:",raw.strip(),re.I):
            lines.append(raw.strip())
            continue
        for part in re.split(r"(?<=[.!?])\s+(?=(?:today|tomorrow|i|we|idea|blocked|stuck|plan|need|learned|tested|built)\b)",raw.strip(),flags=re.I):
            lines.append(label(part)+": "+part)
    return "\n".join(lines)
