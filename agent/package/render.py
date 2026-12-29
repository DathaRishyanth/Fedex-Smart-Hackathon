def esc(text):
    """Untrusted strings must not turn into links or HTML in the view."""
    text = "".join(c for c in text if c.isprintable() or c.isspace())
    for ch in "&<>[]":
        text = text.replace(ch, {"&": "&amp;", "<": "&lt;", ">": "&gt;", "[": "&#91;", "]": "&#93;"}[ch])
    return " ".join(text.split())

def render(p, rows):
    rc, rem = p["root_cause"], p["remediation"]
    out = [f"# {esc(p['incident_id'])}: {p['severity']['level']}",
           f"**What broke:** {esc(p['symptom'])} (first affected: {esc(p['first_affected_component'] or 'none')})",
           f"**Why:** {esc(rc['claim'])}",
           "**What to change (NOT APPLIED):**", "~~~text", rem["proposed_change"].replace("~~~", "---"), "~~~",
           f"**Confidence:** {rc['confidence']:.2f} (heuristic, not calibrated). {esc(rc['confidence_basis'])}",
           f"**Diagnosis status:** {p.get('diagnosis_status', 'unknown')}",
           "**Decision:** pending human approval"]
    if p.get("model_interpretation"):
        item = p["model_interpretation"]
        out += ["", "## Planner interpretation for review", esc(item["hypothesis"]), esc(item["assessment"]),
                "Evidence " + ", ".join(item["ledger_ids"])]
    out.append("Mode " + esc(p["usage"].get("mode", "deterministic")))
    if p["flagged_injections"]:
        out.append(f"**Warning:** possible injection in {', '.join(f['ledger_id'] for f in p['flagged_injections'])}")
    out += ["", "## Chain of evidence"]
    out += [f"- {esc(c['statement'])} ({', '.join(c['ledger_ids'])})" for c in rc["causal_chain"]]
    out += ["", "## Missing evidence"] + [f"- {esc(m)}" for m in p["missing_evidence"]]
    out += ["", "## Impact and plan", f"- Failure domain: {p['failure_domain']}",
            f"- Severity: {p['severity']['justification']}",
            f"- Potential downstream: {esc(', '.join(p['downstream_impact']) or 'none')}", f"- Observed downstream: {esc(', '.join(p.get('observed_downstream_impact', [])) or 'none')}", f"- Targets: {', '.join(rem['files_or_config']) or 'none'}",
            f"- Remedy evidence: {', '.join(rem['evidence_ids']) or 'none'}", f"- Prerequisites: {esc(' '.join(rem['prerequisites']))}", f"- Scope: {esc(rem['impact'])}", f"- Risk: {esc(rem['risk'])}", f"- Validate: {esc(rem['validation_plan'])}", f"- Rollback: {esc(rem['rollback'])}", "", "## Evidence"]
    flagged = {f["ledger_id"] for f in p["flagged_injections"]}
    cited = set(p["evidence"]) | flagged
    for r in rows:
        if r["id"] in cited:
            out.append(f"<details><summary>{r['id']} ({r['source']}){' FLAGGED: untrusted instructions' if r['id'] in flagged else ''}</summary>\n\n```json\n{r['content'].replace('```', chr(39) * 3)}\n```\n</details>")
    return "\n".join(out) + "\n"
