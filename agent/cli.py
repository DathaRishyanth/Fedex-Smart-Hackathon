import argparse, html, json
from pathlib import Path
from agent.llm.planner import select_planner
from agent.pipeline import load_config, run
from agent.connectors.bundle import BundleConnector
from agent.connectors.sqlite_live import SQLiteConnector

def main():
    ap = argparse.ArgumentParser(description="Read-only incident investigation")
    ap.add_argument("bundle")
    ap.add_argument("--out", default="out/run")
    ap.add_argument("--llm", choices=["none", "local", "replay"], help="default local. Use none for offline baseline or --replay TRACE")
    ap.add_argument("--model", help="exact local tool-calling model name")
    ap.add_argument("--replay", help="re-run a previously recorded planner trace against this bundle")
    ap.add_argument("--level2-draft", action="store_true", help="Print the human-readable summary (all runs include the proposal)")
    ap.add_argument("--history", help="JSON list of past incidents; affects only the order hypotheses are tested")
    a = ap.parse_args()
    cfg = load_config()
    history = json.loads(Path(a.history).read_text(encoding='utf-8')) if a.history else ()
    connect = SQLiteConnector if Path(a.bundle).is_file() else BundleConnector
    try:
        planner = select_planner(a.llm, a.model, a.replay)
    except ValueError as exc:
        ap.error(str(exc))
    if history and planner.name != "none":
        ap.error("--history is baseline-only. Provide a history source in the manifest for the planner.")
    result = run(a.bundle, a.out, cfg, planner, history, connect=connect)
    if a.level2_draft:
        view = html.unescape((Path(a.out) / "package.md").read_text(encoding="utf-8").split("## Chain")[0])
    else:
        view = json.dumps({k:result[k] for k in ("incident_id","signal","diagnosis_status","failure_domain","severity","first_affected_component","suspected_cause_component","root_cause","model_interpretation","remediation","decision","missing_evidence","usage") if k in result}, indent=2)
    print("".join(c for c in view if c.isprintable() or c == "\n"))

if __name__ == "__main__":
    main()
