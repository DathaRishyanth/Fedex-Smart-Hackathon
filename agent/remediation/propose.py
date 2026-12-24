"""Proposals are text for a human. Nothing here can apply them."""
from agent.masking import mask

def invert_diff(diff):
    swap = {"+": "-", "-": "+"}
    return "\n".join(swap.get(line[:1], line[:1]) + line[1:] for line in diff.splitlines())

def order_downstream(impacted, lineage):
    return sorted(impacted, key=lambda j: (len(lineage.ancestors(j)), j))

def propose(component, impacted, lineage, playbook, confirmed):
    t = playbook["remediation_template"]
    ordered = order_downstream(impacted, lineage)
    out = {"status": "NOT APPLIED", "proposed_change": "Provisional until the cause is confirmed: " + t["proposed_change"],
           "files_or_config": [], "risk": t["risk"],
           "impact": f"{component} and {len(impacted)} downstream job(s)" + (f": {', '.join(ordered)}" if ordered else ""),
           "validation_plan": t["validation_plan"], "rollback": t["rollback"]}
    if not confirmed:
        out["proposed_change"] = "Collect the missing evidence before changing anything. " + out["proposed_change"]
        return out
    candidate = confirmed["candidate"]
    if candidate is None:
        out["proposed_change"] = "For the proximate cause only: " + t["proposed_change"]
        return out
    r = candidate["record"]
    if r.source == "git":
        commit = r.data.get("commit", "unknown")
        out["proposed_change"] = (f"Revert commit {commit} on {r.component} after review.\n"
                                  f"Proposed patch (not applied, check against the repository):\n{invert_diff(r.data.get('diff', ''))}")
        out["files_or_config"] = [f"{r.component}: commit {commit}"]
        out["rollback"] = f"Re-apply commit {commit}."
    else:
        key = f"{r.data.get('resource')}.{r.data.get('key')}"
        out["proposed_change"] = (f"Restore {key} on {r.component} through IaC.\n"
                                  f"Proposed change (not applied):\n- {r.data.get('new')}\n+ {r.data.get('old')}")
        out["files_or_config"] = [f"{r.component}: {key}"]
        out["rollback"] = f"Set {key} back to {r.data.get('new')}."
    steps = f"In staging, apply the proposal and re-run {component}"
    out["validation_plan"] = f"{steps}{', then ' + ', '.join(ordered) if ordered else ''}. {t['validation_plan']} Confirm the original symptom is gone."
    return {k: mask(v) if isinstance(v, str) else [mask(x) for x in v] for k, v in out.items()}
