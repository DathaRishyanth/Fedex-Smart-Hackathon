"""Paired, blind-input comparison against the offline baseline using a real local model."""
import argparse
import json
import shutil
import tempfile
from collections import Counter
from pathlib import Path

from agent.llm.planner import LocalPlanner
from agent.pipeline import run
from eval.score import score
from eval.stability import bundles


def measure(bundle, out, model):
    with tempfile.TemporaryDirectory() as directory:
        blind = Path(directory) / "input"
        shutil.copytree(bundle, blind, ignore=shutil.ignore_patterns("expected.json"))
        p = run(blind, out, llm=model)
    expected = json.loads((bundle / "expected.json").read_text(encoding='utf-8'))
    rows = json.loads((out / "ledger.json").read_text(encoding='utf-8'))
    events = json.loads((out / "trace.json").read_text(encoding='utf-8'))
    usage = p["usage"]
    return {**score(p, expected, rows), "claim": p["root_cause"]["claim"],
            "model_calls": usage["model_calls"], "token_accounting": usage["token_accounting"],
            "denials": sum(e["action"] == "planner_denied" for e in events),
            "interrupted": any("stopped early" in reason for reason in p["missing_evidence"]),
            "provider_failed": any(e["action"] == "planner_error" for e in events)}


def summarize(rows):
    return {"cases": len(rows), "outcomes": dict(Counter(r["diagnosis_status"] for r in rows)),
            "keyword_matches_on_likely_triggers": sum(r["trigger_correct"] for r in rows),
            "confirmable": sum(r["confirmable"] for r in rows),
            "keyword_mismatches_on_claims": sum(bool(r["false_attribution"]) for r in rows),
            **{key: sum(r[key] for r in rows) for key in (
                "detection_correct", "component_correct", "interrupted", "provider_failed",
                "tool_calls", "model_calls", "tokens", "denials", "wall_clock_s")}}


def compare(out, factory, repeat=1, cases=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    results = {"baseline": {}, "planner": {}}
    for bundle in cases or bundles():
        results["baseline"][bundle.name] = measure(bundle, out / "baseline" / bundle.name, None)
        for n in range(repeat):
            label = f"{bundle.name}-run{n + 1}"
            result = measure(bundle, out / "planner" / label, factory())
            results["planner"][label] = result
            if result["provider_failed"]:
                (out / "partial.json").write_text(json.dumps(results, indent=2))
                raise RuntimeError("Local inference failed. See the run trace. No complete comparison was produced.")
    report = {"runs_per_planner_case": repeat, "summary": {k: summarize(list(r.values())) for k, r in results.items()},
              "results": results}
    (out / "summary.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", help="Local model, or set SIGNALTRACE_MODEL")
    ap.add_argument("--out", required=True, help="Fresh directory")
    ap.add_argument("--repeat", type=int, choices=range(1, 6), default=1)
    args = ap.parse_args()
    LocalPlanner(args.model)  # validate before creating output
    result = compare(args.out, lambda: LocalPlanner(args.model), args.repeat)
    print(json.dumps(result["summary"], indent=2))
