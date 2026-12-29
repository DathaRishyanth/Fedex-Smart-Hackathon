"""Validate a run and optional human receipt offline without changing either."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
from agent.package.validate import validate, validate_citations


def fingerprint(package, rows, hypotheses, trace):
    payload = json.dumps([package, rows, hypotheses, trace], sort_keys=True,
                         separators=(",", ":"), allow_nan=False)
    return sha256(payload.encode()).hexdigest()


def verify(folder, receipt=None):
    def read(name):
        return json.loads((Path(folder) / name).read_text(encoding="utf-8"))
    p, rows, hypotheses, trace = map(read, ("package.json", "ledger.json", "hypotheses.json", "trace.json"))
    validate("package", p)
    ids = set()
    for row in rows:
        validate("ledger_row", row)
        if row["id"] in ids or sha256(row["content"].encode()).hexdigest() != row["sha256"]:
            raise ValueError("duplicate or damaged record")
        ids.add(row["id"])
    validate_citations(p, ids)
    for h in hypotheses:
        validate("hypothesis", h)
        if set(h["supporting_ledger_ids"] + h.get("contradicting_ledger_ids", [])) - ids:
            raise ValueError("unresolved hypothesis reference")
    for n, step in enumerate(trace, 1):
        if step["step"] != n or set(step.get("ledger_ids", [])) - ids:
            raise ValueError("broken trace")
    if (trace[-1]["action"] != "human_gate" or trace[-1]["status"] != "NOT APPLIED"
            or trace[-1]["decision"] != p["decision"] or trace[-2]["action"] != "recommend"
            or trace[-2]["kind"] != p["remediation"]["kind"]
            or trace[-2]["ledger_ids"] != p["remediation"]["evidence_ids"]):
        raise ValueError("gate or recommendation mismatch")
    digest = fingerprint(p, rows, hypotheses, trace)
    if receipt is not None:
        validate("receipt", receipt)
        datetime.fromisoformat(receipt["reviewed_at"].replace("Z", "+00:00"))
        if receipt["review_sha256"] != digest:
            raise ValueError("decision belongs to a different investigation")
    return digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("receipt", type=Path, nargs="?")
    args = parser.parse_args()
    decision = json.loads(args.receipt.read_text(encoding="utf-8")) if args.receipt else None
    if args.receipt and not isinstance(decision, dict):
        parser.error("expected a JSON decision object")
    print("Verified", verify(args.folder, decision), "· NOT APPLIED")
