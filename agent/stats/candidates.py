"""Cheap candidate generation from changes and error logs, ranked before any model sees them."""
import json, re
from agent.triage.triage import parse_ts

STOP = set("error errors failed failure task with from service step column field table query value false true "
           "this that into than message warning exceeded resource limit change update dataset".split())

def tokens(text):
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    words = re.findall(r"[a-z0-9]+(?:_[a-z0-9]+)*", text.lower())
    words += [part for word in words for part in word.split("_") if "_" in word]
    return {w for w in words if (len(w) >= 4 or w.isdigit() and len(w) == 3) and w not in STOP}

def change_text(r):
    return " ".join(str(r.data.get(k, "")) for k in ("message", "diff", "resource", "key", "old", "new"))

def matches(playbook, source, text):
    return any(s["source"] == source and re.search(s["pattern"], text, re.I) for s in playbook["signals"])

def build(component, onset, errors, items, lineage, playbook, window_hours, history=()):
    """errors: [(ledger_id, record)] for the first affected component."""
    scope = {component} | lineage.ancestors(component)
    symptom_words = tokens(" ".join(r.data["message"] for _, r in errors))
    out = []
    for lid, r in items:
        if r.source not in ("git", "config") or r.component not in scope:
            continue
        age = (parse_ts(onset) - parse_ts(r.ts)).total_seconds() / 3600
        if age > window_hours or age < -window_hours:
            continue
        shared = sorted(tokens(change_text(r)) & symptom_words)
        class_match = matches(playbook, r.source, json.dumps(r.data))
        hint = any(h.get("change_source") == r.source for h in history)
        score = 2 * bool(shared) + class_match + 0.5 * hint + 1 / (1 + abs(age)) - 0.2 * (r.component != component)
        out.append({"lid": lid, "record": r, "age_hours": age, "shared": shared, "class_match": class_match,
                    "score": round(score, 4)})
    return sorted(out, key=lambda c: (-c["score"], c["lid"]))
