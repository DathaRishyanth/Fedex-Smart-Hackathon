"""Runs every bundle three times live and once from a masked recording; compares outcomes."""
import json, sys, tempfile
from pathlib import Path
from agent.connectors.base import RecordingConnector, ReplayConnector
from agent.connectors.bundle import BundleConnector
from agent.masking import mask
from agent.pipeline import load_config, run

ROOT = Path(__file__).resolve().parent.parent
SUITES = ("scenarios", "scenarios_heldout")

def outcome(p):
    return [p["is_real_incident"], p["first_affected_component"], p["failure_domain"], p["severity"]["level"],
            p["root_cause"]["claim"], p["root_cause"]["confidence"], p["evidence"], p["remediation"]]

def bundles():
    return [b for s in SUITES for b in sorted((ROOT / s).iterdir())]

def check(bundle, tmp):
    runs = [run(bundle, Path(tmp) / str(i)) for i in range(3)]
    tapes = []
    def recording(audit, root):
        rec = RecordingConnector(BundleConnector(audit, root))
        tapes.append(rec)
        return rec
    run(bundle, Path(tmp) / "rec", connect=recording)
    tape = json.loads(mask(json.dumps(tapes[0].tape)))
    manifest = tapes[0].manifest
    replayed = run(bundle, Path(tmp) / "replay", connect=lambda audit, root: ReplayConnector(audit, tape, manifest))
    steps = len(json.loads((Path(tmp) / "0" / "trace.json").read_text(encoding='utf-8')))
    return {"stable_3_runs": len({json.dumps(outcome(p)) for p in runs}) == 1,
            "replay_same_cause": replayed["root_cause"]["claim"] == runs[0]["root_cause"]["claim"],
            "tool_calls": runs[0]["usage"]["tool_calls"], "trace_events": steps,
            "max_wall_clock_s": max(p["usage"]["wall_clock_s"] for p in runs)}

def main():
    results = {}
    for b in bundles():
        with tempfile.TemporaryDirectory() as tmp:
            results[b.name] = check(b, tmp)
    summary = {"bundles": len(results), "model": load_config()["llm"],
               "stable": sum(r["stable_3_runs"] for r in results.values()),
               "replay_same_cause": sum(r["replay_same_cause"] for r in results.values()),
               "max_tool_calls": max(r["tool_calls"] for r in results.values()),
               "total_tool_calls_one_pass": sum(r["tool_calls"] for r in results.values()),
               "max_wall_clock_s": max(r["max_wall_clock_s"] for r in results.values())}
    (ROOT / "deliverables").mkdir(exist_ok=True)
    (ROOT / "deliverables" / "stability.json").write_text(json.dumps({"summary": summary, "results": results}, indent=1))
    print(json.dumps(summary, indent=1))
    sys.exit(0 if summary["stable"] == summary["replay_same_cause"] == summary["bundles"] else 1)

if __name__ == "__main__":
    main()
