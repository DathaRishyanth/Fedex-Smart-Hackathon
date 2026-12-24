import json, re
from datetime import datetime, timedelta
from pathlib import Path
from agent.triage.anomaly import anomalies

PLAYBOOKS = Path(__file__).resolve().parents[2] / "playbooks"
BAD_STATES = {"failed", "timeout", "zombie"}

def load_playbooks(directory=PLAYBOOKS):
    """Every *.json file is a failure class. Adding a file adds a class."""
    return {p["class"]: p for p in (json.loads(f.read_text(encoding='utf-8')) for f in sorted(Path(directory).glob("*.json")))}

def parse_ts(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))

def find_symptoms(items, cfg, detected_at=None):
    """items: [(ledger_id, record)]. Returns {component: [(ts, ledger_id, kind)]}."""
    found, series = {}, {}
    low = parse_ts(detected_at) - timedelta(hours=cfg.get("incident_window_hours",6)) if detected_at else None
    latest_success = {}
    for _,r in items:
        if r.source == "runs" and r.data.get("status") == "success":
            latest_success[r.component] = max(latest_success.get(r.component,parse_ts(r.ts)), parse_ts(r.ts))
    for lid, r in items:
        kind = None
        if r.source == "logs" and r.data.get("severity") in ("ERROR", "CRITICAL"):
            kind = "error log"
        elif r.source == "runs" and r.data.get("status") in BAD_STATES:
            kind = "failed run"
        elif r.source == "orchestrator" and r.data.get("state") in BAD_STATES:
            kind = "failed task"
        elif r.source == "metrics":
            series.setdefault((r.component, r.data["name"]), []).append((r.ts, r.data["value"], lid))
        if kind and (not low or parse_ts(r.ts)>=low) and (r.component not in latest_success or parse_ts(r.ts) >= latest_success[r.component]):
            found.setdefault(r.component, []).append((r.ts, lid, kind))
    for (component, name), points in series.items():
        for ts, _, lid in anomalies(points, cfg["anomaly_z"], cfg["anomaly_min_points"]):
            if (not low or parse_ts(ts)>=low) and (component not in latest_success or parse_ts(ts)>=latest_success[component]):
                found.setdefault(component, []).append((ts, lid, f"anomalous {name}"))
    return {c: sorted(v,key=lambda x:(parse_ts(x[0]),x[1],x[2])) for c, v in found.items()}

def group_alerts(alerts,lineage,minutes):
    remaining=sorted(alerts,key=lambda x:(parse_ts(x[1].ts),x[0])); groups=[]
    while remaining:
        group=[remaining.pop(0)]
        changed=True
        while changed:
            changed=False
            for item in remaining[:]:
                if any(lineage.connected(item[1].component,r.component) and abs((parse_ts(item[1].ts)-parse_ts(r.ts)).total_seconds())<=minutes*60 for _,r in group):
                    group.append(item); remaining.remove(item); changed=True
        groups.append(group)
    return sorted(groups,key=lambda g:max(parse_ts(r.ts) for _,r in g))

def first_affected(symptoms, lineage):
    if not symptoms:
        return None
    roots = [c for c in symptoms if not any(parse_ts(symptoms[a][0][0]) <= parse_ts(symptoms[c][0][0]) for a in lineage.ancestors(c) & set(symptoms))] or list(symptoms)
    return min(roots, key=lambda c: (parse_ts(symptoms[c][0][0]), c))

def recent_changes(items, component, onset, lineage, hours):
    scope = {component} | lineage.ancestors(component)
    low = parse_ts(onset) - timedelta(hours=hours)
    return sorted(((lid, r) for lid, r in items if r.source in ("git", "config") and r.component in scope
                   and low <= parse_ts(r.ts) <= parse_ts(onset)), key=lambda x: x[1].ts, reverse=True)

def classify(texts, playbooks, minimum):
    """texts: [(source, content)] for the first affected component and its changes."""
    scores = {name: sum(s["weight"] for s in pb["signals"]
                        if any(src == s["source"] and re.search(s["pattern"], body, re.I) for src, body in texts))
              for name, pb in playbooks.items()}
    best = max(scores.values(), default=0)
    winners = [n for n, v in scores.items() if v == best]
    return (winners[0] if best >= minimum and len(winners) == 1 else "generic"), scores

def severity(component, impacted, runs, detected_at=None):
    scope = [r for r in runs if r.component in {component, *impacted}]
    reasons = []
    if any(r.data.get("criticality") == "high" for r in scope):
        reasons.append("a high-criticality job is in the blast radius")
    if detected_at and any(r.data.get("status") in BAD_STATES and r.data.get("sla_deadline") and parse_ts(r.data["sla_deadline"]) <= parse_ts(detected_at) for r in scope):
        reasons.append("a failed job has passed its recorded SLA deadline")
    elif any(r.data.get("status") in BAD_STATES and r.data.get("sla_deadline") for r in scope):
        reasons.append("a failed job has an SLA at risk; breach not established")
    if len(impacted) >= 2:
        reasons.append(f"{len(impacted)} downstream jobs depend on it")
    level = ["SEV4", "SEV3", "SEV2", "SEV1"][len(reasons)]
    return level, "; ".join(reasons) or "no business-critical, SLA or downstream effect seen"
