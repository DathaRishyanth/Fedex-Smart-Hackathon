"""Check the packaged runs, usage and distribution manifest entirely offline."""
from hashlib import sha256
from pathlib import Path
import json
from agent.review import verify

BASE = Path(__file__).resolve().parent


def main():
    manifest = (BASE / "SHA256SUMS.txt").read_text(encoding="utf8").splitlines()
    for line in manifest:
        expected, filename = line.split("  ", 1)
        if sha256((BASE/filename).read_bytes()).hexdigest() != expected:
            raise ValueError("Distribution file differs: "+filename)
    results = BASE / "results"
    usage = json.loads((results/"usage.json").read_text(encoding="utf8"))
    keys = {p.name for p in results.iterdir() if p.is_dir()}
    if keys != {d["folder"] for d in usage["runs"]} or len(keys) != len(usage["runs"]):
        raise ValueError("result list differs")
    for row in usage["runs"]:
        path = results/row["folder"]
        if row["review_sha256"] != verify(path):
            raise ValueError("review ID differs")
        if row["review_sha256"] not in (path/"report.html").read_text(encoding="utf8"):
            raise ValueError("HTML review ID differs")
        p = json.loads((path/"package.json").read_text(encoding="utf8"))
        u = p["usage"]
        if (row["reads"], row["model_calls"], row["input"], row["output"], row["kind"]) != (
                u["tool_calls"], u["model_calls"],u["tokens"]["input"],u["tokens"]["output"],p["remediation"]["kind"]):
            raise ValueError("usage or action differs")
    if any(round(sum(d[k] for d in usage["runs"]), 3) != v for k,v in usage["totals"].items()):
        raise ValueError("totals differ")
    print(f"Verified {len(manifest)} distribution files and {len(keys)} review packages.")


if __name__=="__main__":
    main()
