"""Runs every bundle with expected.json removed from the agent's view, then scores."""
import json, shutil, sys, tempfile
from pathlib import Path
from agent.pipeline import run
from eval.score import score

ROOT = Path(__file__).resolve().parent.parent

def run_one(bundle, out):
    with tempfile.TemporaryDirectory() as tmp:
        blind = Path(tmp) / "bundle"
        shutil.copytree(bundle, blind, ignore=shutil.ignore_patterns("expected.json"))
        package = run(blind, out)
    ledger = Path(out) / "ledger.json"
    rows = json.loads(ledger.read_text(encoding='utf-8')) if ledger.exists() else []
    return package, score(package, json.loads((Path(bundle) / "expected.json").read_text(encoding='utf-8')), rows)

def main(outdir="out", suite="scenarios"):
    results = {b.name: run_one(b, Path(outdir) / b.name)[1] for b in sorted((ROOT / suite).iterdir())}
    def rate(key):
        vals = [r[key] for r in results.values() if r[key] is not None]
        return f"{sum(vals) / len(vals):.2f} (n={len(vals)})" if vals else "n/a"
    summary = {k: rate(k) for k in ("detection_correct", "component_correct", "class_correct", "root_cause_correct",
                                    "false_attribution", "evidence_coverage", "brier", "injection_flag_ok")}
    for r, name in ((r, n) for n, r in results.items()):
        if r["false_attribution"] or r["root_cause_correct"] is False:
            print("WRONG:", name)
    Path(outdir, "scores.json").write_text(json.dumps({"summary": summary, "results": results}, indent=1))
    print(json.dumps(summary, indent=1))

if __name__ == "__main__":
    main(*sys.argv[1:])
