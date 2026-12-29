"""Bounded investigation loop: candidates -> evidence plan -> falsification -> rule confidence."""
from agent.budget import BudgetExceeded
from agent.hypotheses.engine import change_confidence, hypothesis
from agent.masking import mask
from agent.planner.dag import Task, execute
from agent.stats import candidates
from agent.triage.triage import parse_ts
from agent.reader.injection import sanitize

def describe(r):
    if r.source == "git":
        return mask(f"commit '{r.data.get('message')}'")
    return mask(f"config {r.data.get('resource')}.{r.data.get('key')} {r.data.get('old')} -> {r.data.get('new')}")

def investigate_cause(ctx):
    """ctx: dict with component, onset, items, lineage, playbook, symptom_kinds, connector, ledger, budget, trace, cfg, llm, history."""
    cfg, trace, component, onset = ctx["cfg"], ctx["trace"], ctx["component"], ctx["onset"]
    playbook = ctx["playbook"]
    errors = [(i, r) for i, r in ctx["items"] if r.source == "logs" and r.component == component
              and r.data.get("severity") in ("ERROR", "CRITICAL") and r.data.get("message")
              and parse_ts(r.ts) >= parse_ts(onset)]
    errors_match = any(candidates.matches(playbook, "logs", r.data["message"]) for _, r in errors)
    hypotheses, results, stopped = [], [], None
    windows = [cfg["change_lookback_hours"], cfg["lookback_expanded_hours"]][: cfg["max_rounds"]]
    tested = set()
    try:
        for round_no, window in enumerate(windows, 1):
            found = candidates.build(component, onset, errors, ctx["items"], ctx["lineage"], playbook, window, ctx["history"])
            new = [c for c in found if c["lid"] not in tested][: cfg["max_candidates"]]
            trace.add("round", number=round_no, window_hours=window, candidates=[c["lid"] for c in new])
            new = _rerank(new, ctx)
            tasks = [Task(c["lid"], "logs", {"component": component, "until": c["record"].ts}) for c in new]
            evidence = execute(tasks, ctx["connector"], ctx["budget"])
            preceding = [c for c in found if c["age_hours"] >= 0]
            for c in new:
                tested.add(c["lid"])
                task, records = evidence[c["lid"]]
                returned = [ctx["ledger"].add(r, {"source": task.source, "params": task.params}) for r in records]
                trace.add("countercheck", source=task.source, params=task.params, ledger_ids=returned, candidate=c["lid"])
                prior = [r for r in records if r.data.get("severity") in ("ERROR", "CRITICAL")
                         and parse_ts(r.ts) < parse_ts(c["record"].ts)
                         and candidates.tokens(sanitize(r.data.get("message", ""))[0]) & candidates.tokens(" ".join(e.data["message"] for _,e in errors))]
                prior_ids = [ctx["ledger"].add(r, {"source": task.source, "params": task.params}) for r in prior]
                existed = bool(prior) or c["age_hours"] < 0
                confidence, reasons = change_confidence(c, existed, errors_match, len(preceding) == 1)
                h = hypothesis(len(hypotheses) + 1,
                               f"Likely trigger: {describe(c['record'])} on {c['record'].component} preceded and is linked to: {', '.join(ctx['symptom_kinds'])} on {component}",
                               [c["lid"]] + [i for i, _ in errors],
                               {"source": task.source, "params": task.params},
                               "errors on the component already existed before this change, or the change came after onset")
                h["status"] = "rejected" if confidence == 0 else "supported" if confidence >= cfg["confirm_threshold"] else "inconclusive"
                h["contradicting_ledger_ids"] = prior_ids
                hypotheses.append(h)
                results.append({"h": h, "confidence": confidence, "reasons": reasons, "candidate": c, "prior": prior_ids})
                trace.add("hypothesis", id=h["id"], status=h["status"], confidence=confidence, reasons=reasons)
            if any(r["h"]["status"] == "supported" for r in results) and len(new) < cfg["max_candidates"] and round_no == len(windows):
                break
            if round_no < len(windows):
                trace.add("loop", reason=f"checking competing and older changes; widening to {windows[round_no]}h")
    except BudgetExceeded as e:
        stopped = str(e)
        trace.add("stop", reason=stopped)

    # An error that states its own cause, with no change linked to it.
    if errors and not any(c["candidate"]["shared"] or c["h"]["status"] == "supported" for c in results):
        explicit = [(i, r) for i, r in errors if candidates.matches(playbook, "logs", r.data["message"])]
        if explicit:
            lid, r = explicit[0]
            h = hypothesis(len(hypotheses) + 1,
                           f"Proximate cause only: {component} failed with: {mask(r.data['message'])} (the underlying trigger is not established)",
                           [lid], {"source": "logs", "params": {"component": component, "until": r.ts}},
                           "a change with a direct link to this error exists")
            h["status"] = "supported" if not stopped else "open"
            hypotheses.append(h)
            results.append({"h": h, "confidence": 0.6 if not stopped else 0.3, "candidate": None, "prior": [], "proximate": True,
                            "reasons": ["the error states a cause; no linked change found"]})
            trace.add("hypothesis", id=h["id"], status=h["status"], confidence=results[-1]["confidence"], reasons=results[-1]["reasons"])
    v = verdict(results, cfg)
    if stopped and v["confirmed"]:
        v = {"confirmed": None, "confidence": min(v["confidence"], .4), "basis": "investigation budget exhausted before all checks completed", "missing": ["complete remaining falsification checks"]}
    return v, hypotheses, stopped

def _rerank(new, ctx):
    llm = ctx["llm"]
    if len(new) < 2 or llm.calls >= ctx["cfg"]["max_model_calls"]:
        return new
    # Aliases and numbers only: no names, messages or diffs reach the model.
    ids = {f"c{n}": c for n, c in enumerate(new, 1)}
    features = [{"id": k, "source": c["record"].source, "hours_before_onset": c["age_hours"], "linked_to_error": bool(c["shared"]),
                 "class_match": c["class_match"], "upstream": c["record"].component != ctx["component"]} for k, c in ids.items()]
    try:
        order = llm.rerank(features)
        if order is None:
            return new
        if sorted(order) != sorted(ids):
            raise ValueError("reply is not a permutation of the candidates")
    except Exception as e:  # any provider failure falls back to the statistical order
        ctx["trace"].add("rerank_failed", error=f"{type(e).__name__}")
        return new
    ctx["trace"].add("rerank", order=[ids[k]["lid"] for k in order])
    return [ids[k] for k in order]

def verdict(results, cfg):
    ranked = sorted(results, key=lambda r: (-r["confidence"], r["h"]["id"]))
    supported = [r for r in ranked if r["h"]["status"] == "supported"]
    if supported and (len(supported) == 1 or supported[0]["confidence"] - supported[1]["confidence"] >= 0.15):
        top = supported[0]
        missing = ["what triggered the error: no linked change was found"] if top.get("proximate") else []
        return {"confirmed": top, "confidence": top["confidence"], "basis": "; ".join(top["reasons"]), "missing": missing}
    if supported:
        return {"confirmed": None, "confidence": 0.4, "basis": "competing explanations are too close to separate",
                "missing": [f"evidence that separates: {' | '.join(r['h']['claim'] for r in supported[:3])}"]}
    open_ones = [r for r in ranked if r["confidence"] > 0]
    missing = [f"a direct link between the symptom and: {r['h']['claim']}" for r in open_ones[:3]]
    return {"confirmed": None, "confidence": min(open_ones[0]["confidence"], 0.5) if open_ones else 0.0,
            "basis": "no hypothesis reached the confirmation threshold" if results else "no testable hypothesis",
            "missing": missing or ["a code or config change, or an error that states a cause"]}
