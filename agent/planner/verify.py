"""Evidence policy, independent of model preferences and failure class labels."""
from dataclasses import dataclass
from datetime import timedelta
from math import isfinite
import re

from agent.hypotheses.engine import hypothesis
from agent.planner.evidence import values
from agent.planner.protocol import InvalidAction
from agent.stats.candidates import STOP
from agent.triage.triage import BAD_STATES, parse_ts

# Exclude structural and ubiquitous vocabulary. No incident names or known error strings.
NOISE = STOP | set("success timeout critical unknown information info false first before after detected "
                   "missing invalid removed added redacted secret personal token email card phone "
                   "config logs data code status during timeout input output expected received earlier "
                   "source change updated record version connection check details request operation".split())


def identifiers(text):
    return {w for w in re.findall(r"[\w]+", text.casefold()) if len(w) >= 4 and w not in NOISE and not w.isdecimal()}


def facts(record):
    data = record.data
    if record.source == "git":
        return [data.get("diff") or data.get("message", "")]
    if record.source == "config":
        return [str(data.get(k, "")) for k in ("resource", "key", "old", "new")]
    if record.source == "logs":
        return [data.get("message", "")]
    if record.source == "metrics":
        return [data.get("name", "")]
    if record.source == "orchestrator":
        return [data.get("detail", "")]
    return list(values(data))


def terms(record, quote=None):
    body = identifiers(" ".join(str(x) for x in facts(record)))
    return body if quote is None else body & identifiers(quote)


def link_terms(proofs, records):
    # Require a meaningful value on every hop. Avoid matching isolated substrings in IDs.
    links = [terms(row, proof["quote"]) for row, proof in zip(records, proofs)]
    pairs = [a & b for a, b in zip(links, links[1:])]
    if not all(pairs):
        return []
    return sorted(set.union(*pairs))


def numeric_link(trigger, symptom, a):
    """Optional normalized contract. Compare an actual measurement with both limits."""
    before, after = trigger.data, symptom.data
    if trigger.source != "config" or a["bridge"]:
        return None
    if any(not isinstance(before.get(k), str) or not before[k] or before[k] != after.get(k)
           for k in ("constraint_id", "unit")):
        return None
    old, new, actual = before.get("old"), before.get("new"), after.get("actual")
    if not all(type(n) in (int, float) and abs(n) < 1e100 and isfinite(n) for n in (old, new, actual)):
        return None
    if str(new) != a["trigger"]["quote"] or str(actual) != a["symptom"]["quote"]:
        return None
    bound = before.get("bound")
    if (bound == "max" and new < actual <= old) or (bound == "min" and old <= actual < new):
        return f"{bound} changed from {old} to {new} {before['unit']}. Observed {actual} {before['unit']}"
    return None


def prior_evidence(ev, trigger, symptom, keys):
    """Independent veto: do not let model-selected windows hide an earlier matching failure."""
    reject, conflicts = [], []
    low = ev.onset - timedelta(hours=ev.ctx["cfg"]["lookback_expanded_hours"])
    when = parse_ts(trigger.ts)
    for lid, r in ev.rows.items():
        if r.component != ev.first or not low <= parse_ts(r.ts) < ev.onset:
            continue
        if parse_ts(r.ts) < when:
            if r.source == "logs" and r.data.get("severity") in ("ERROR", "CRITICAL"):
                if set(keys) & terms(r) or (symptom.source == "logs" and r.data.get("message") == symptom.data.get("message")):
                    reject.append(lid)
        elif r.source == "runs" and r.data.get("status") == "success":
            conflicts.append(lid)
    return reject, conflicts


@dataclass
class Case:
    h: dict
    args: dict
    result: dict
    links: list
    rejected: list
    conflicts: list
    measurement: str | None = None
    score: float = 0.0
    reason: str = "awaiting probe assessment"
    interpretation: str = ""

    @property
    def trigger(self):
        return self.args["trigger"]["id"]

    def summary(self):
        return {"id": self.h["id"], "hypothesis": self.h["claim"], "status": self.h["status"],
                "trigger": self.trigger, "symptom": self.args["symptom"]["id"], "finding": self.reason,
                "contradictions": self.h.get("contradicting_ledger_ids", [])[:4],
                "probe": self.result, "interpretation": self.interpretation}


def challenge(ev, args, displayed, number):
    proofs = [args["trigger"], *args["bridge"], args["symptom"]]
    records = [ev.proof(p, displayed) for p in proofs]
    trigger, symptom = records[0], records[-1]
    ids = [p["id"] for p in proofs]
    if len(set(ids)) != len(ids) or ids[-1] not in ev.symptoms:
        raise InvalidAction("use distinct records ending in an N0 symptom")
    if trigger.source not in {"git", "config", "source_data", "logs", "orchestrator", "metrics"}:
        raise InvalidAction("trigger requires a change, source observation or timed operating condition")
    if any(r.component not in ev.parents | {ev.first} or r.source in ("history", "alerts") for r in records):
        raise InvalidAction("use an upstream or local mechanism, never a downstream effect or historical label")
    if trigger.source == "metrics" and not any(i == ids[0] for _, i, _ in ev.ctx["symptoms"].get(trigger.component, [])):
        raise InvalidAction("a normal metric sample cannot be the trigger")
    if trigger.source == "logs" and trigger.data.get("severity") not in ("ERROR", "CRITICAL", "WARNING", "WARN"):
        raise InvalidAction("a diagnostic log alone cannot establish a trigger")
    if trigger.source == "orchestrator" and trigger.data.get("state") in ("success", "running"):
        raise InvalidAction("a healthy task is not a trigger")
    if trigger.source == "config" and trigger.data.get("old") == trigger.data.get("new"):
        raise InvalidAction("no visible change to configuration")
    if len(records) == 3 and not parse_ts(trigger.ts) <= parse_ts(records[1].ts) <= parse_ts(symptom.ts):
        raise InvalidAction("intermediate evidence is out of chronological order")
    probe = args["probe"]
    if ev.nodes.get(probe["node"]) not in {ev.first, trigger.component}:
        raise InvalidAction("countercheck must test the trigger or first affected node")
    measurement = numeric_link(trigger, symptom, args)
    links = link_terms(proofs, records)
    if "bound" in trigger.data and "constraint_id" in trigger.data and "actual" in symptom.data:
        # A common word must never override contrary typed values.
        links = [trigger.data["constraint_id"]] if measurement else []
    veto, conflicts = prior_evidence(ev, trigger, symptom, links)
    h = hypothesis(number, args["hypothesis"], ids, probe, args["falsifier"])
    result = ev.read(probe, trigger)
    case = Case(h, args, result, links, veto, conflicts, measurement)
    if parse_ts(trigger.ts) >= ev.onset:
        case.rejected = [ids[0]]
        case.reason = "trigger did not precede onset"
    elif veto:
        case.reason = "matching errors predate the proposed trigger"
    elif conflicts:
        case.reason = "successful run between trigger and onset"
    elif not links:
        case.reason = "no verified identifier connecting the quoted observations"
    h["contradicting_ledger_ids"] = list(dict.fromkeys(case.rejected + conflicts))
    return case


def assess(ev, case, args, displayed):
    h = case.h
    if h["status"] != "open":
        raise InvalidAction("only a pending challenge can be assessed")
    check = args["evidence"]
    ids = [proof["id"] for proof in check]
    if len(set(ids)) != len(ids) or not set(ids) <= set(case.result["ids"]):
        raise InvalidAction("assessment must cite distinct probe results")
    for proof in check:
        ev.proof(proof, displayed)
    if not ids and case.result["ids"]:
        raise InvalidAction("cite the observed probe result")
    case.interpretation = args["interpretation"]
    h["status"] = "inconclusive"
    if case.rejected:
        h["status"] = "rejected"
    elif args["outcome"] == "reject" and ids:
        h["status"] = "rejected"
        case.reason = "model identified counterevidence in the probe"
        h["contradicting_ledger_ids"] = list(dict.fromkeys(h["contradicting_ledger_ids"] + ids))
    elif case.conflicts or not case.links:
        return
    elif args["outcome"] != "retain":
        case.reason = "probe did not resolve this hypothesis"
    elif case.result["more"] or case.result["quarantined"]:
        case.reason = "partial probe, obtain a complete countercheck"
    else:
        trigger = ev.rows[case.trigger]
        symptom = ev.rows[case.args["symptom"]["id"]]
        independent = [ev.rows[i] for i in ids if i not in h["supporting_ledger_ids"]]
        # A meaningful control is an observed normal run before the proposed change,
        # a second abnormal signal, or an independent record sharing the mechanism.
        control = any(r.source == "runs" and r.data.get("status") == "success" and
                      parse_ts(r.ts) < parse_ts(trigger.ts) for r in independent)
        if control:
            failures = [i for i in case.result["ids"] if ev.rows[i].data.get("status") in
                        BAD_STATES and parse_ts(ev.rows[i].ts) < parse_ts(trigger.ts)]
            if failures:
                h["contradicting_ledger_ids"] = failures
                case.reason = "conflicting baseline runs require further evidence"
                return
        another = any(i in ev.symptoms and i not in h["supporting_ledger_ids"]
                      and ev.rows[i].source != symptom.source for i in ids)
        corroborates = any(terms(r) & set(case.links) and r.source not in (trigger.source, symptom.source)
                           for r in independent)
        if not (control or another or corroborates):
            case.reason = "missing independent control, mechanism observation or second symptom source"
            return
        sources = {ev.rows[i].source for i in ids + h["supporting_ledger_ids"]}
        if len(sources) < 2:
            case.reason = "single-source hypothesis"
            return
        h["supporting_ledger_ids"] += [i for i in ids if i not in h["supporting_ledger_ids"]]
        age = ev.onset - parse_ts(trigger.ts)
        case.score = round(.60 + .10 * control + .10 * corroborates + .05 * another
                           + .05 * (len(sources) >= 3) - .20 * (age > timedelta(hours=24)), 2)
        case.reason = ("Precedence and linked observations across " + str(len(sources)) +
                       " sources. Shared identifiers include " + ", ".join(case.links[:4]) +
                       ". Checks include " + ", ".join(name for ok, name in (
                           (control, "healthy baseline"), (another, "second symptom source"),
                           (corroborates, "independent mechanism evidence")) if ok))
        if age > timedelta(hours=24):
            case.reason += ". Older trigger penalty applied"
        if case.score >= ev.ctx["cfg"]["confirm_threshold"]:
            h["status"] = "supported"


def choose(ev, cases, selected):
    if selected.h["status"] != "supported" or any(c.h["status"] == "open" for c in cases):
        raise InvalidAction("finish requires a supported hypothesis and no unassessed tests")
    if any(c.trigger != selected.trigger and c.h["status"] == "supported"
           and selected.score - c.score < .15 for c in cases):
        raise InvalidAction("competing explanations too close to separate, abstain")
    # Recheck after later reads. Unexamined matching changes are unresolved competitors.
    for lid, r in ev.rows.items():
        if lid == selected.trigger or r.component not in ev.parents | {ev.first}:
            continue
        if (r.source in ("git", "config", "source_data") and parse_ts(r.ts) < ev.onset
                and (terms(r) & set(selected.links) or r.data.get("constraint_id") in selected.links)):
            if (not any(c.trigger == lid and c.rejected for c in cases)
                    and (r.source in ("git", "config") or lid not in selected.h["supporting_ledger_ids"])):
                raise InvalidAction("another retrieved trigger shares the mechanism, test alternatives or abstain")
    trigger = ev.rows[selected.trigger]
    a = selected.args
    # Only retrieved excerpts become factual RCA text. The model's hypothesis remains labelled separately.
    claim = (f"Likely trigger: {trigger.source} on {trigger.component} at {trigger.ts} "
             f"“{a['trigger']['quote']}” preceded “{a['symptom']['quote']}” on {ev.first}.")
    if selected.measurement:
        claim += " " + selected.measurement + "."
    if a["bridge"]:
        claim += f" Intermediate observation “{a['bridge'][0]['quote']}”."
    h = {**selected.h, "claim": claim}
    candidate = {"record": trigger, "shared": selected.links, "lid": selected.trigger}
    return {"confirmed": {"h": h, "candidate": candidate}, "confidence": selected.score,
            "basis": selected.reason, "missing": []}
