"""Observe -> Detect -> Investigate -> Diagnose -> Remediate -> Package. Ends at the human gate."""
import json
from pathlib import Path
from agent.budget import Budget, BudgetExceeded
from agent.connectors.bundle import BundleConnector
from agent.guardrails.audit import AuditLog
from agent.guardrails.policy import read_only
from agent.ledger.ledger import Ledger
from agent.lineage.graph import Lineage
from agent.llm.base import make_llm
from agent.llm.planner import Planner
from agent.planner.evidence import clean_record
from agent.planner.loop import Investigation
from agent.planner.protocol import VERSION
from agent.masking import mask, mask_data
from agent.package.render import render
from agent.package.html_report import render_html
from agent.reader.quarantine import read
from agent.remediation.propose import propose
from agent.package.validate import validate, validate_citations
from agent.rca.loop import investigate_cause
from agent.traces.trace import Trace
from agent.triage import triage

ROOT = Path(__file__).resolve().parents[1]
ORDER = ("alerts", "runs", "orchestrator", "metrics", "logs", "git", "config", "source_data", "history")

def load_config():
    return json.loads((ROOT / "config" / "default.json").read_text(encoding='utf-8'))

def investigate(connector, manifest, cfg, budget, trace, ledger, llm, history):
    items, stopped, hypotheses, verdict, flagged = [], None, [], None, {}
    autonomous = isinstance(llm, Planner)
    calls_before, tokens_before = llm.calls, dict(llm.tokens)
    try:
        for source in (ORDER[:5] if autonomous else ORDER):
            if autonomous and source not in manifest["sources"]:
                continue
            if source in ("source_data", "history") and source not in manifest.get("sources", {}):
                continue
            budget.step()
            params = {"until": manifest["detected_at"]}
            records = connector.query(source, params)
            ids = [ledger.add(r, {"source": source, "params": params}) for r in records]
            for lid, r in zip(ids, records):
                items.append((lid, clean_record(r, lid, flagged)))
            trace.add("query", source=source, params=params, ledger_ids=ids)
    except BudgetExceeded as e:
        stopped = str(e)
        trace.add("stop", reason=stopped)

    playbooks = triage.load_playbooks()
    runs = [r for _, r in items if r.source == "runs"]
    lineage = Lineage(runs)
    symptoms = triage.find_symptoms(items, cfg, manifest["detected_at"])
    alerts = [(i, r) for i, r in items if r.source == "alerts"]
    alert_groups = triage.group_alerts(alerts, lineage, cfg.get("alert_group_minutes", 120))
    selected_alerts = alert_groups[-1] if alert_groups else []
    related = {c: v for c, v in symptoms.items() if any(lineage.connected(c, r.component) for _, r in selected_alerts)}
    symptoms = related if selected_alerts else symptoms
    component = triage.first_affected(symptoms, lineage)
    trace.add("group_alerts", groups=[[i for i,_ in g] for g in alert_groups], selected=[i for i,_ in selected_alerts])
    chain, missing, impacted = [], [], []
    domain, level, why = "generic", "NONE", "no persistent anomaly, error log or failed run found"

    if component:
        impacted = sorted(lineage.descendants(component))
        onset = symptoms[component][0][0]
        changes = triage.recent_changes(items, component, onset, lineage, cfg["change_lookback_hours"])
        own = {lid for _, lid, _ in symptoms[component]} | {lid for lid, _ in changes}
        texts = [(i, r.source, json.dumps(r.data, sort_keys=True)) for i, r in items if i in own]
        domain, scores = triage.classify([(s, body) for _, s, body in texts], playbooks, cfg["min_class_score"])
        suggestion = None if autonomous else _quarantined_read(llm, cfg, texts, set(playbooks), flagged, trace)
        if domain == "generic" and suggestion:
            domain = suggestion
            trace.add("classify_by_reader", chosen=domain)
        trace.add("classify", component=component, scores=scores, chosen=domain)
        level, why = triage.severity(component, impacted, runs, manifest["detected_at"])
        kinds = sorted({k for _, _, k in symptoms[component]})
        # Read current contextual evidence selected by the playbook. Optional data sources are only fetched when present.
        context_ids = []
        for i, r in items:
            if r.component in {component, *lineage.ancestors(component)} and r.source in playbooks[domain].get("evidence_checklist", []) + ["source_data", "history"]:
                context_ids.append(i)
        trace.add("playbook_context", domain=domain, ledger_ids=context_ids, expected_sources=playbooks[domain].get("evidence_checklist", []))
        impact_run_ids = [i for i,r in items if r.source == "runs" and r.component in {component,*impacted}]
        if impact_run_ids:
            chain.append({"statement": "Severity and dependency scope assessed using retrieved run metadata: " + why, "ledger_ids": impact_run_ids})
        chain.append({"statement": f"{component} first showed {symptoms[component][0][2]} at {onset}. Observed symptoms include {', '.join(kinds)}",
                      "ledger_ids": [lid for _, lid, _ in symptoms[component]]})
        for lid, r in changes:
            what = r.data.get("message") or f"{r.data.get('resource')}.{r.data.get('key')}"
            chain.insert(0, {"statement": mask(f"A {r.source} change preceded the first symptom on {r.component} at {r.ts}: {what} (timing only, not proven causal)"),
                             "ledger_ids": [lid]})
        for down in impacted:
            if down in symptoms and triage.parse_ts(symptoms[down][0][0]) >= triage.parse_ts(onset):
                chain.append({"statement": f"downstream {down} showed symptoms afterwards",
                              "ledger_ids": [lid for _, lid, _ in symptoms[down]]})
        context = {
            "component": component, "onset": onset, "items": items, "lineage": lineage, "playbook": playbooks[domain],
            "symptom_kinds": kinds, "connector": connector, "ledger": ledger, "budget": budget, "trace": trace,
            "cfg": cfg, "llm": llm, "history": history, "manifest": manifest, "symptoms": symptoms,
            "playbooks": playbooks, "alerts": selected_alerts, "flagged": flagged}
        if autonomous:
            verdict, hypotheses, loop_stop = Investigation(context).run()
            domain = verdict["domain"]
        else:
            verdict, hypotheses, loop_stop = investigate_cause(context)
        stopped = stopped or loop_stop
        missing += verdict["missing"]
        if "error log" not in kinds:
            missing.append(f"no error log from {component}")
        signal_ids = [i for i, r in selected_alerts if lineage.connected(component, r.component)]
    else:
        signal_ids = [i for i, _ in selected_alerts]
    if stopped:
        missing.append(f"investigation stopped early: {stopped}")
    signal = "; ".join(dict.fromkeys(mask(r.data.get("summary", "alert")) for i, r in alerts if i in signal_ids)) or (f"Persistent symptom on {component}" if component else "no alert in bundle")
    if signal_ids:
        chain.append({"statement": f"alert received: {signal}", "ledger_ids": signal_ids})

    claim, confidence, basis = "not confirmed", 0.0, "no affected component found"
    if verdict:
        confidence, basis = verdict["confidence"], verdict["basis"]
        top = verdict["confirmed"]
        if top:
            claim = top["h"]["claim"]
            if top.get("candidate") and not top["candidate"]["shared"]:
                claim = claim.replace("Likely trigger:", "Possible trigger:", 1)
                missing.append("direct mechanism linking the change to the failure; class and timing alone are not enough")
            chain.append({"statement": claim, "ledger_ids": top["h"]["supporting_ledger_ids"]})
    if autonomous and component and verdict.get("interpretation"):
        cause = verdict["confirmed"]["candidate"]["record"].component
        if cause != component:
            scope = (lineage.descendants(cause) & lineage.ancestors(component)) | {component, cause}
            run_ids = [i for i, r in items if r.source == "runs" and r.component in scope]
            if run_ids:
                chain.insert(0, {"statement": f"Run inputs and outputs connect {cause} upstream of {component}.",
                                 "ledger_ids": run_ids})
    if autonomous and component:
        # Level 01 never constructs a patch from unverified model prose or a source sample.
        remediation = propose(component, impacted, lineage, playbooks["generic"], None)
        remediation["risk"] = "A plausible correlation can still be coincidental. Verify before changing any system."
        remediation["proposed_change"] = "Review the evidence and request further investigation if necessary. No change proposed at Level 01."
    elif component:
        remediation = propose(component, impacted, lineage, playbooks[domain], verdict["confirmed"] if verdict else None)
    else:
        remediation = {"status": "NOT APPLIED", "proposed_change": "No change proposed; keep monitoring.", "files_or_config": [],
                       "risk": "A real problem with no recorded symptom would be missed.", "impact": "none",
                       "validation_plan": "Check that the signal returns to baseline.", "rollback": "nothing to roll back"}
    top = verdict["confirmed"] if verdict else None
    status = "proximate_only" if top and top.get("proximate") else ("likely_trigger" if top["candidate"]["shared"] else "possible_trigger") if top else "inconclusive" if component or stopped else "no_incident_detected"
    if not component and not items:
        status = "insufficient_observations"
        missing.append("no telemetry was retrieved")
    # An alert without adequate related observations is not a confident false alarm.
    if not component and selected_alerts and not any(r.source in ("metrics","runs","logs","orchestrator") and any(lineage.connected(r.component,a.component) for _,a in selected_alerts) for _,r in items):
        status = "insufficient_observations"
        missing.append("no related telemetry was retrieved for the alert")
    usage = {"models": list(llm.models) if llm.calls > calls_before else [],
             "tokens": {k: llm.tokens[k] - tokens_before[k] for k in llm.tokens},
             "tool_calls": connector.calls, "wall_clock_s": round(budget.elapsed, 3),
             "model_calls": llm.calls - calls_before,
             "mode": llm.name if autonomous else ("deterministic" if llm.name == "none" else "legacy_" + llm.name),
             "token_accounting": ("incomplete" if llm.incomplete_usage else "estimated" if llm.estimated else "reported")
                                 if autonomous and llm.name == "local" and llm.calls > calls_before else "no_provider_meter"}
    if autonomous:
        usage.update(protocol_sha256=VERSION, temperature=llm.temperature, planner_turns=usage["model_calls"])
        if llm.name == "replay":
            usage["model_calls"] = 0
            usage["models"] = []
    extra = {"model_interpretation": verdict["interpretation"]} if verdict and verdict.get("interpretation") else {}
    return hypotheses, {**extra,
        "incident_id": manifest["incident_id"], "detected_at": manifest["detected_at"], "signal": signal,
        "is_real_incident": component is not None, "failure_domain": domain,
        "severity": {"level": level, "justification": why},
        "first_affected_component": component, "downstream_impact": impacted,
        "observed_downstream_impact": sorted(d for d in impacted if d in symptoms and triage.parse_ts(symptoms[d][0][0]) >= triage.parse_ts(symptoms[component][0][0])) if component else [],
        "diagnosis_status": status,
        "suspected_cause_component": top["candidate"]["record"].component if top and top.get("candidate") else component if top else None,
        "timeline": sorted([{"ts":r.ts,"source":r.source,"component":r.component,"ledger_id":i} for i,r in items if i in {x for c in chain for x in c["ledger_ids"]}], key=lambda x:(triage.parse_ts(x["ts"]),x["ledger_id"])),
        "alert_groups": [[i for i,_ in g] for g in alert_groups],
        "selected_alert_ids": signal_ids,
        "root_cause": {"claim": claim, "causal_chain": chain, "confidence": confidence, "confidence_basis": basis},
        "symptom": signal, "evidence": sorted({i for c in chain for i in c["ledger_ids"]}),
        "missing_evidence": missing, "remediation": remediation, "decision": "pending_human_approval",
        "flagged_injections": [{"ledger_id": i, "reason": flagged[i]} for i in sorted(flagged)],
        "usage": usage,
        "trace_path": "trace.json"}

def _quarantined_read(llm, cfg, texts, categories, flagged, trace):
    """Only the reader sees free text, masked and delimited, and only its validated fields come back."""
    if getattr(llm, "name", "none") == "anthropic":
        return None
    if not texts or llm.calls >= cfg["max_model_calls"]:
        return None
    try:
        result = read(llm, [(i, mask(body)) for i, _, body in texts], categories)
    except Exception as e:  # provider or format failure: rules carry on alone
        trace.add("reader_failed", error=type(e).__name__)
        return None
    if result is None:
        return None
    category, items = result
    for i in items:
        flagged.setdefault(i, "quarantined reader reported instructions aimed at the investigator")
    return category

def run(bundle, out, cfg=None, llm=None, history=(), connect=BundleConnector):
    cfg = cfg or load_config()
    llm = llm or make_llm(cfg)
    out = Path(out).resolve()
    source = Path(bundle).resolve()
    if out == source or source in out.parents or out in source.parents:
        raise ValueError("report output must be outside the investigated bundle")
    for name in ("audit.jsonl", "package.json", "package.md", "ledger.json", "hypotheses.json", "trace.json", "report.html"):
        target = out / name
        if target.is_symlink() or (target.exists() and target.stat().st_nlink > 1):
            raise ValueError("refusing linked report target: " + name)
    out.mkdir(parents=True, exist_ok=True)
    audit = AuditLog(out / "audit.jsonl")
    trace, ledger = Trace(), Ledger()
    connector = None
    try:
        with read_only(audit):
            connector = connect(audit, bundle)
            hypotheses, package = investigate(connector, connector.manifest, cfg, Budget(cfg["max_steps"], cfg["max_seconds"]),
                                              trace, ledger, llm, history)
            package = mask_data(package)
            hypotheses = mask_data(hypotheses)
            validate("package", package)
            validate_citations(package, [r["id"] for r in ledger.rows])
            known = {r["id"] for r in ledger.rows}
            for h in hypotheses:
                validate("hypothesis", h)
                if not set(h["supporting_ledger_ids"] + h.get("contradicting_ledger_ids", [])) <= known:
                    raise ValueError("hypothesis cites nonexistent evidence")
    finally:
        if connector is not None and hasattr(connector, "close"):
            connector.close()
        audit.close()
    (out / "package.json").write_text(json.dumps(package, indent=1))
    (out / "package.md").write_text(render(package, ledger.rows), encoding="utf-8")
    (out / "ledger.json").write_text(json.dumps(ledger.rows, indent=1))
    (out / "hypotheses.json").write_text(json.dumps(hypotheses, indent=1))
    (out / "trace.json").write_text(json.dumps(trace.events, indent=1))
    (out / "report.html").write_text(render_html(package, ledger.rows, hypotheses, trace.events),encoding="utf-8")
    return package
