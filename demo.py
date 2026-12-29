"""Run a synthetic telemetry producer separately from the read-only investigator."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
import tempfile
import webbrowser

from agent.review import verify
from verify_submission import ROOT, read, replay


def demo(out, model=None, interval=.25):
    with tempfile.TemporaryDirectory(prefix="signaltrace-telemetry-") as tmp:
        db = Path(tmp) / "events.sqlite"
        print("Streaming synthetic records into a new SQLite database.", flush=True)
        subprocess.run([sys.executable, "-m", "agent.live", "--produce", "--db", str(db),
                        "--bundle", str(ROOT/"examples/clock"), "--interval", str(interval)], check=True)
        if model:
            print("Using a local model on the completed read-only snapshot.", flush=True)
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT/"run_ollama_cpu_v6.py"),
                            str(db), "--model", model, "--out", str(out)], check=True)
        else:
            print("Replaying saved planner choices against fresh SQLite reads. No inference.", flush=True)
            replay(db, ROOT/"evidence/clock", out)
    print("Verified review", verify(out))
    p = read(out/"package.json")
    print(p["signal"], "·", p["diagnosis_status"], "·", p["root_cause"]["confidence"])
    print(p["remediation"]["proposed_change"])
    print("NOT APPLIED · Pending human approval")
    print(out/"report.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Use a new local inference run instead of recorded choices")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    path = ROOT/"out"/datetime.now(timezone.utc).strftime("demo-%Y%m%d-%H%M%S-%f")
    demo(path, args.model)
    if not args.no_browser:
        webbrowser.open((path/"report.html").as_uri())
