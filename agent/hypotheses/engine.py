"""Hypotheses carry a falsifying check. Confidence comes from these rules, never from a model."""
from agent.package.validate import validate

def hypothesis(n, claim, supporting, query, expected_if_false):
    h = {"id": f"H{n}", "claim": claim, "supporting_ledger_ids": supporting,
         "falsifying_check": {"query": query, "expected_if_false": expected_if_false}, "status": "open"}
    validate("hypothesis", h)
    return h

def change_confidence(candidate, symptom_preexisted, errors_match_class, sole):
    """Returns (confidence, reasons). Zero means falsified."""
    if candidate["age_hours"] < 0 or symptom_preexisted:
        return 0.0, ["rejected: the symptom was present before this change"]
    score, reasons = 0.3, ["precedes first symptom"]
    if candidate["shared"]:
        score += 0.3
        reasons.append("error text shares terms with the change: " + ", ".join(candidate["shared"]))
    if candidate["class_match"] and errors_match_class:
        score += 0.15
        reasons.append("change and errors fit the same failure class")
    if sole:
        score += 0.15
        reasons.append("only change in scope")
    # Without a direct link, coincidence in time is not enough.
    if not candidate["shared"] and not (candidate["class_match"] and errors_match_class):
        score = min(score, 0.45)
    if candidate["age_hours"] > 24:
        score -= 0.2
        reasons.append("more than 24h old")
    return round(max(score, 0.0), 2), reasons
