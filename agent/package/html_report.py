"""Standalone Level 02 review. Every dynamic string is escaped."""
from agent.package.gate import gate, CSP_HASH, STYLE
from agent.review import fingerprint
import html
import json


def e(value):
    return html.escape(str(value), quote=True)


def links(ids):
    return " ".join(f'<a href="#{e(i)}">{e(i)}</a>' for i in ids)


def pretty(data):
    return "<pre>" + e(json.dumps(data, indent=2, ensure_ascii=False)) + "</pre>"


CSS = """
*{box-sizing:border-box}body{font:15px/1.5 system-ui,sans-serif;background:#f4f6fa;color:#18253b;margin:0}
main{max-width:1080px;margin:auto;padding:24px;overflow-wrap:anywhere}
header,footer,.line{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
header{border-bottom:2px solid #202d46;padding-bottom:14px;margin-bottom:22px}
.brand{font-size:23px;font-weight:750;letter-spacing:-1px}.brand b{color:#6135a3}
small,.muted{color:#53627a}small{font-size:13px}h1,h2,p{margin:0 0 10px}h1{font-size:26px;line-height:1.25}
h2{font-size:19px;margin-top:2px}p:last-child{margin:0}
.tag{font-size:12px;border:1px solid #c9d4e4;border-radius:6px;padding:4px 9px;font-weight:600;background:#fff}
.overline{font-size:11px;font-weight:750;letter-spacing:1.25px;text-transform:uppercase;color:#53627a}
section{padding:20px 23px;margin-bottom:15px;border-radius:10px;background:white;border:1px solid #d9e1ed}
.top{border-top:4px solid #6436a5}.grid{display:grid;grid-template-columns:1.3fr 1.3fr 1fr 1fr;gap:13px;margin:17px 0}
.metric{border-left:2px solid #d7deeb;padding-left:13px;min-width:0}.metric strong{display:block;font-size:18px}
.callout{background:#f3effa;border-radius:6px;padding:15px 17px;margin-bottom:13px}.callout .overline{color:#56318c}
a{display:inline-block;padding:1px 6px;background:#ece8f8;color:#4a2d82;text-decoration:none;font:13px/1.65 monospace;border-radius:4px}
a:hover,a:focus{outline:2px solid #7753b4}summary{cursor:pointer;font-weight:600}
pre{font:13px/1.55 ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f6fa;padding:14px;border-radius:6px}
article,details+details{border-top:1px solid #e2e7ef;padding-top:12px;margin-top:12px}
article p{margin:6px 0}.status{color:#3b4f69;background:#eff3fa}.rejected{color:#973922;background:#fff2eb}
.supported{color:#006650;background:#e5f6ef}li{padding:5px 0}.row{display:grid;grid-template-columns:42px 110px 1fr;gap:10px;padding:9px 0;border-bottom:1px solid #e2e7ef}
:target{background:#fff6da;outline:2px solid #e7bd68;scroll-margin:20px}.row strong{color:#56318c}
footer{padding:4px 0 20px}strong{font-weight:650}details[open]>summary{margin-bottom:10px}
@media(max-width:680px){main{padding:12px}section{padding:15px}.grid{grid-template-columns:1fr 1fr}.row{grid-template-columns:32px 1fr}.row span:last-child{grid-column:2}h1{font-size:21px}}
@media print{body{background:white}main{padding:0}article,.row{break-inside:avoid}}
"""


def activity(events):
    steps = []
    read = None
    for event in events:
        action = event["action"]
        if action == "planner_read":
            read = event["result"]
        if action == "planner_denied":
            steps.append((event["turn"], "denied", e(event["reason"])))
        if action != "planner_call":
            continue
        name, args = event["call"]["name"], event["call"]["arguments"]
        label = next((args[k] for k in ("question", "falsifier", "interpretation", "missing") if k in args), "")
        if name == "finish":
            label = f"Selected {args['id']} for review under {args['domain']}."
        description = e(label)
        if read:
            detail = f"{read['source']} · {read['node']} · {read['window']} · {read['matched']} matched"
            description += f"<br><small>{e(detail)}</small> {links(read['ids'])}"
            read = None
        steps.append((event["turn"], name, description))
    return "".join(f'<div class="row"><small>{e(n):0>2}</small><strong>{e(name)}</strong><span>{d}</span></div>'
                   for n, name, d in steps)


def render_html(p, rows, hypotheses, trace):
    plan = p["remediation"]
    gate_html = gate(fingerprint(p, rows, hypotheses, trace))
    fields = [("Target", ", ".join(plan["files_or_config"]) or "No edit requested"),
              ("Prerequisites", " ".join(plan["prerequisites"])), ("Risk", plan["risk"]),
              ("Impact", plan["impact"]), ("Validation", plan["validation_plan"]), ("Rollback", plan["rollback"])]
    review = "".join(f"<dt>{title}</dt><dd>{e(body)}</dd>" for title, body in fields if body)
    root, usage = p["root_cause"], p["usage"]
    mode = usage.get("mode", "deterministic")
    badge = {"local": "Local LLM", "replay": "Recorded decisions · offline replay",
             "deterministic": "Deterministic baseline"}.get(mode, mode)
    events = activity(trace)
    chain = "".join(f'<li>{e(c["statement"])} {links(c["ledger_ids"])}</li>' for c in root["causal_chain"])
    inference = p.get("model_interpretation")
    reasoning = ""
    if inference:
        reasoning = f"""<div class="callout"><div class="overline">Planner interpretation · review required</div>
        <p>{e(inference['hypothesis'])}</p><p>{e(inference['assessment'])} {links(inference['ledger_ids'])}</p></div>"""
    cases = []
    for h in hypotheses:
        against = h.get("contradicting_ledger_ids", [])
        cases.append(f"""<article><div class="line"><strong>{e(h['id'])} · Hypothesis</strong>
        <span class="tag status {e(h['status'])}">{e(h['status'])}</span></div>
        <p>{e(h['claim'])}</p><p><small>Test against</small> {e(h['falsifying_check']['expected_if_false'])}</p>
        <small>Evidence</small> {links(h['supporting_ledger_ids'])}
        {'<small>Counterevidence</small> ' + links(against) if against else ''}</article>""")
    flagged = {r["ledger_id"] for r in p["flagged_injections"]}
    used = set(p["evidence"]) | flagged
    for h in hypotheses:
        used.update(h["supporting_ledger_ids"] + h.get("contradicting_ledger_ids", []))
    for step in trace:
        if step["action"] == "planner_read":
            used.update(step["ledger_ids"])
    entries = []
    for r in rows:
        if r["id"] in used or r["id"] in plan["evidence_ids"]:
            item = json.loads(r["content"])
            label = f"{r['id']} · {r['source']} · {item['component']} · {item['ts']}"
            if r["id"] in flagged:
                label += " · flagged untrusted text"
            entries.append(f"""<details id="{e(r['id'])}"><summary>{e(label)}</summary>
                {pretty(item['data'])}<small>SHA-256 {e(r['sha256'])}</small></details>""")
    gaps = "".join(f"<li>{e(gap)}</li>" for gap in p["missing_evidence"])
    metrics = [("First affected", p["first_affected_component"] or "Unknown"),
               ("Suspected origin", p["suspected_cause_component"] or "Unconfirmed"),
               ("Confidence score", f"{root['confidence']:.2f} / 1"),
               ("Severity", p["severity"]["level"])]
    stats = "".join(f'<div class="metric"><div class="overline">{e(k)}</div><strong>{e(v)}</strong></div>' for k, v in metrics)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{CSP_HASH}'; form-action 'none'; style-src 'unsafe-inline'; base-uri 'none'">
    <title>SignalTrace | {e(p['incident_id'])}</title><style>{CSS}{STYLE}</style></head><body><main>
    <header><div class="brand">Signal<b>Trace</b> <small> &nbsp; Level 02</small></div>
    <span class="tag">{e(badge)}</span><span class="tag">Read only · Pending human approval</span></header>
    <section class="top"><div class="line"><small>{e(p['incident_id'])} · {e(p['detected_at'])}</small>
    <strong>{e(p['diagnosis_status'].replace('_',' ').capitalize())}</strong></div>
    <h1>{e(p['signal'])}</h1><div class="grid">{stats}</div>
    <p><strong>Diagnosis</strong> &nbsp; {e(root['claim'])}</p>
    <p><small>{e(root['confidence_basis'])}. The score is a heuristic.</small></p>
    <div class="plan"><div class="line"><span class="overline">Proposed action · {e(plan['kind'].replace('_',' '))} · NOT APPLIED</span>
    <a href="#gate">Review decision ↓</a></div><p>{e(plan['proposed_change'])}</p>{links(plan['evidence_ids'])}</div>
    {'<strong>Missing evidence</strong><ul>'+gaps+'</ul>' if gaps else ''}
    {'<strong>Flagged untrusted text</strong> '+links(sorted(flagged)) if flagged else ''}</section>
    <section><h2>Risk, verification and recovery</h2><dl>{review}</dl></section>
    {gate_html}
    <section><h2>Scope and impact</h2>{reasoning}<p>{e(p['failure_domain'].replace('_',' '))} · {e(p['severity']['justification'])}</p>
    <p>Observed downstream &nbsp; <strong>{e(', '.join(p['observed_downstream_impact']) or 'None observed')}</strong>
    &nbsp; · &nbsp; Potential downstream &nbsp; <strong>{e(', '.join(p['downstream_impact']) or 'None known')}</strong></p></section>
    {'<section><h2>Hypotheses and counterevidence</h2>'+''.join(cases)+'</section>' if cases else ''}
    {'<section><h2>Investigation decisions</h2>'+events+'</section>' if events else ''}
    <section><h2>Evidence by claim</h2><ol>{chain}</ol><details><summary>Chronological timeline</summary>{pretty(p['timeline'])}</details></section>
    <section><h2>Evidence records</h2>{''.join(entries)}</section>
    <section><h2>Audit</h2><details><summary>Full approval package</summary>{pretty(p)}</details>
    <details><summary>Run settings, usage and full trace</summary>{pretty(usage)}{pretty(trace)}</details></section>
    <footer><small>SignalTrace · Level 02</small><small>{e(usage.get('planner_turns', 0))} planner turns · {e(usage.get('model_calls', 0))} model calls · {e(usage['tool_calls'])} evidence reads · {e(usage['wall_clock_s'])} s</small></footer>
    </main></body></html>"""
