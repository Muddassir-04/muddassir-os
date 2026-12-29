"""Read-only links between reviewed summaries from different providers."""
import re
from collections import defaultdict
import vault

TOPICS = {
    "Retrieval": (r"rag|retrieval|embeddings?|vector search", "Check whether three sample questions retrieve the expected passages."),
    "Orchestration": (r"agents?|orchestration|mcp|tool calling", "Compare two workflows on the same three fictional tasks."),
    "Evaluation": (r"precision|recall|f1|false positives?|evaluation", "Review one missed case and one false alarm before changing the threshold."),
    "Python": (r"python|pytest|fastapi", "Turn one repeated example into a small regression test."),
    "Writing": (r"writing|linkedin|storytelling", "Draft one personal lesson for private review."),
}


def patterns(db):
    groups = defaultdict(list)
    for item in vault.records(db):
        if item.source not in vault.PROVIDERS or item.state not in ("Open", "Reviewed"):
            continue
        for topic, (terms, _) in TOPICS.items():
            if re.search(r"\b(?:" + terms + r")\b", item.body, re.I):
                groups[item.project.casefold(), topic].append(item)
    results = []
    for (_, topic), items in groups.items():
        seen = set()
        evidence = []
        for item in items:
            key = re.sub(r"[\W_]+", " ", item.body.casefold()).strip()
            if key not in seen:
                evidence.append(item)
                seen.add(key)
        providers = {m.source for m in evidence}
        if len(providers) < 2:
            continue
        evidence.sort(key=lambda m: (m.state != "Open", m.due or "9999", -m.id))
        first = evidence[0]
        other = next(m for m in evidence if m.source != first.source)
        action = (f"Review open {first.kind.lower()} [M{first.id}] first."
                  if first.state == "Open" else TOPICS[topic][1])
        title = f"{first.project} / {topic}  •  {len(evidence)} summaries across {len(providers)} assistants"
        lines = [title]
        for m in (first, other):
            lines.append(f"[M{m.id}] {m.source} · {m.observed or 'date unknown'} · {m.body}")
        lines.append("Suggested next step — " + action)
        results.append(((first.state != "Open", first.due or "9999", -len(providers), -len(evidence), title),
                        "\n".join(lines)))
    return [text for _, text in sorted(results)]


def report(db, brief=False):
    rows = patterns(db)
    if not rows:
        return "" if brief else ("No shared topics yet. Review distinct summaries from two assistants "
            "under the same project. Topics include " + ", ".join(TOPICS) + ".")
    return "Shared topics · keyword matches in reviewed summaries only\n\n" + "\n\n".join(rows[:1] if brief else rows)
