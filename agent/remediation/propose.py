"""Pure advisory policy. Its only inputs are the verdict and already retrieved evidence."""
import json
import re
from agent.masking import mask_data

NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._:/-]{0,159}")
VALUE = re.compile(r"[-A-Za-z0-9_][A-Za-z0-9._:/+-]{0,79}")
RESTRICTED = re.compile(r"credential|secret|token|password|private.?key|certificat|auth|iam|firewall|grants?|permissions?|roles?|access|allow.?list|polic(y|ies)", re.I)


def safe(value, pattern=NAME):
    return isinstance(value, str) and pattern.fullmatch(value) and ".." not in value


def config_plan(row, domain, plan):
    data, owner = row["data"], row["component"]
    key, resource = data.get("key"), data.get("resource")
    if not all(map(safe, (resource, key))):
        return "Obtain the resource and exact configuration key from its owner."
    target = f"{owner} / {resource}.{key}"
    if domain == "auth_connectivity" or RESTRICTED.search(target):
        plan.update(kind="access_review", files_or_config=[target],
                    proposed_change=f"Ask the security owner to compare {target} with the last approved policy. Scope any exception to the failing identity, operation and resource. Do not restore broad privileges or expired credentials.",
                    risk="Restoring an obsolete grant or certificate may expose data or interrupt other identities.",
                    validation_plan="In an isolated policy simulator, require the intended operation to succeed and an unrelated identity and operation to remain denied. Check certificate validity and network scope where relevant.",
                    rollback="Withdraw any proposed exception if a negative control passes. Retain the approved policy snapshot and escalate to the owner.")
        return None
    old, new = data.get("old"), data.get("new")
    if old == new or not all(type(v) in (int, float, bool) or safe(v, VALUE) for v in (old, new)):
        return "Obtain distinct, unmasked prior and current scalar values from an authorized configuration history."
    if str(old).lower() in {"set", "present", "unknown", "redacted", "masked", "***"}:
        return f"Request the last valid value for {target} through its owner. A presence flag cannot reconstruct the value."
    before, after = [json.dumps(v, allow_nan=False) for v in (old, new)]
    plan.update(kind="configuration", files_or_config=[target],
                proposed_change=f"Restore only {target} from {after} to {before} in a proposed configuration revision. Confirm the active value still matches {after} and the prior value is compatible.",
                rollback=f"If validation fails, discard the revision. If separately released and symptoms worsen, restore the captured pre-change snapshot ({target} at {after}) and isolate affected output.")
    unit = data.get("unit")
    if data.get("bound") in ("max", "min") and safe(unit):
        plan["validation_plan"] += f" Include boundary tests immediately below, at and above both {after} and {before} {unit}. Confirm valid inputs pass and invalid inputs are rejected."
    return None


def git_plan(row, plan):
    data = row["data"]
    paths = data.get("paths", [data.get("file") or data.get("path")])
    commit = data.get("commit")
    revision = commit if isinstance(commit, str) and re.fullmatch("[0-9a-fA-F]{7,64}", commit) else None
    paths = [p for p in paths if safe(p)] if isinstance(paths, list) else []
    if not revision and not paths:
        return "Obtain the exact commit or affected file, plus a scoped diff and a known-good revision."
    target = row["component"]
    if safe(data.get("repository")):
        target += " / " + data["repository"]
    if revision:
        target += " / commit " + revision
    if paths:
        target += " / " + ", ".join(paths[:20])
    else:
        plan["prerequisites"].append("Resolve the cited revision to its repository and affected path before editing. No path was supplied.")
    changes = data.get("diff", "")
    lines = [s for s in changes.splitlines() if s.startswith(("+", "-")) and not s.startswith(("+++", "---"))] if isinstance(changes, str) else []
    if not lines:
        return "Obtain a scoped before/after diff from the owning repository."
    advice = f"Restore only the implicated behavior in {target}. Preserve unrelated edits and compare with the last passing revision."
    # Only a small declarative field definition is safe to show as an inverse illustration.
    if len(lines) == 1 and re.fullmatch(r"- ?[a-zA-Z_]\w{0,60} (?:STRING|INT64|FLOAT64|BOOL|DATE|TIMESTAMP)", lines[0]):
        advice += "\nProposed field restoration (illustration only)\n+" + lines[0][1:]
    removed = [s[1:].strip() for s in lines if s.startswith("-")]
    if len(removed) == 1 and len(lines) == 2 and re.fullmatch(r"[A-Za-z0-9_.(),= ']{2,110}",removed[0]):
        advice += "\nPrior fragment for comparison only: " + removed[0]
    plan.update(kind="code", proposed_change=advice, files_or_config=[target],
                rollback="Discard the candidate if tests regress. For a separately released change, restore the saved pre-fix build and reconcile any outputs produced since that release.")
    return None


def propose(package, candidate, rows, lineage, playbook):
    root = package["root_cause"]
    first = package["first_affected_component"]
    origin = package["suspected_cause_component"]
    status = package["diagnosis_status"]
    refs = next((c["ledger_ids"] for c in root["causal_chain"] if c["statement"] == root["claim"]), [])
    flagged = {f["ledger_id"] for f in package["flagged_injections"]}
    refs = [i for i in refs if i not in flagged]
    scope = set(package["downstream_impact"])
    if origin:
        scope.update(lineage.descendants(origin))
    scope.difference_update({origin, first})
    downstream = sorted(scope, key=lambda c: (len(lineage.ancestors(c)), c))
    observed = package["observed_downstream_impact"]
    components = list(dict.fromkeys(c for c in [origin, first, *downstream] if c))
    impact = (f"Review scope: {', '.join(components) or 'no localized component'}. "
              f"Observed downstream symptoms: {', '.join(observed) or 'none recorded'}. Other dependencies are potential exposure only.")
    plan = dict(status="NOT APPLIED", kind="investigate", files_or_config=[], impact=impact,
                evidence_ids=refs or [i for i in package["evidence"] if i not in flagged][:12],
                prerequisites=[], proposed_change="Hold changes pending investigation.",
                risk="Changing an unverified cause could extend the outage or obscure the original fault.",
                validation_plan="Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.",
                rollback="No change proposed. Preserve the current baseline and evidence for comparison.")
    if status == "no_incident_detected":
        plan.update(kind="monitor", proposed_change="Keep monitoring through the next scheduled run. Reopen if the signal persists.",
                    risk="Sparse telemetry may hide an intermittent fault.",
                    validation_plan="Check the next run status, freshness deadline and metric baseline.")
        return plan
    template = playbook["remediation_template"]
    why = None
    if status != "likely_trigger" or not candidate or root["confidence"] < 0.60:
        why = template.get("investigation", "Request a matched healthy control and a directly linked change.")
    elif candidate not in refs or not safe(origin) or not safe(first):
        why = "Obtain a clean, directly cited trigger and verified component identifiers."
    else:
        row = next((json.loads(r["content"]) for r in rows if r["id"] == candidate), None)
        if not row or row["component"] != origin or row["source"] not in ("config", "git"):
            why = "Request the producer's source contract, a failing sample and the corresponding configuration or code revision."
        else:
            trial = {**plan, "prerequisites":["Verify the cited version against current state and capture a restore point. Stop on drift."],
                     "risk":template["risk"] + " A reversal can break consumers that depend on the newer behavior.",
                     "validation_plan":f"Reproduce the failure in isolation. {template['validation_plan']} Compare the same failed input and a passing control before and after the proposed edit. Check {', '.join(components)} for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression."}
            if row["source"] == "git":
                why = git_plan(row, trial)
            else:
                why = config_plan(row, package["failure_domain"], trial)
            if not why:
                if trial["kind"] != "access_review":
                    trial["validation_plan"] += " " + template.get("investigation", "")
                return mask_data(trial)
    plan["risk"] = template["risk"] + " Acting before attribution may obscure the cause."
    plan["prerequisites"] = [why, *package["missing_evidence"]]
    plan["proposed_change"] = f"Hold changes. {why}"
    return mask_data(plan)
