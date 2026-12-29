"""Replay V6 choices against fresh reads, offline. Does not invoke an LLM."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from agent.llm.planner import Planner
from agent.connectors.bundle import BundleConnector
from agent.connectors.sqlite_live import SQLiteConnector
from agent.package.validate import validate, validate_citations
from agent.planner.protocol import digest
from run_ollama_cpu_v6 import load_config, run, plan_request, decode_action

ROOT = Path(__file__).resolve().parent


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class RecordedChoices(Planner):
    """Recreate the action menu from the current observations before each decision."""
    name = "replay"
    model = "offline-replay"
    temperature = 0

    def __init__(self, turns):
        super().__init__()
        self.turns = turns
        self.error = None

    def decide(self, state, timeout, max_tokens):
        try:
            turn = self.turns[self.calls - 1]
            messages, schema, menu, cap = plan_request(state)
            check(turn["turn"] == self.calls, "turn order")
            check(turn["messages_sha256"] == digest(messages), "visible evidence or prompt differs")
            check(turn["instructions_sha256"] == digest([messages[0], schema]), "action schema differs")
            check(turn["output_limit"] == min(cap, max_tokens), "output limit differs")
            check(turn["candidate_paths"] == list(menu["paths"]), "candidate paths differ")
            check(turn["offered_tests"] == list(menu["probes"]), "offered tests differ")
            check(turn["available_targets"] == list(menu["inspect"]), "read targets differ")
            return decode_action(json.dumps(turn["selection"]), schema, menu)
        except (ValueError, KeyError, IndexError) as error:
            self.error = self.error or f"turn {self.calls} rejected ({error})"
            raise


def ledger_records(rows):
    return [{k: v for k, v in row.items() if k != "timestamp"} for row in rows]


def replay(bundle, saved, output=None):
    pkg = read(saved / "package.json")
    diag = read(saved / "ollama_cpu.json")
    ledger = read(saved / "ledger.json")
    # The saved package is Level 01. Validate common fields using the older schema.
    validate("archive", pkg)
    validate_citations({**pkg, "remediation": {"kind": "investigate", "evidence_ids": []}}, [r["id"] for r in ledger])
    for row in ledger:
        check(sha256(row["content"].encode()).hexdigest() == row["sha256"], "ledger checksum")
    check(pkg["decision"] == "pending_human_approval" and
          pkg["remediation"]["status"] == "NOT APPLIED", "review boundary")
    turns = diag["turns"]
    recorded = pkg["usage"]
    check(recorded["model_calls"] == len(turns), "planner turn count")
    for k in ("input", "output"):
        check(sum(t[k] for t in turns) == recorded["tokens"][k], "token totals")
    planner = RecordedChoices(turns)
    cfg = load_config()
    cfg.update(model_timeout_s=diag["timeout_s"], max_state_bytes=min(7200, cfg["max_state_bytes"]))
    with TemporaryDirectory(prefix="signaltrace-check-") as folder:
        fresh = Path(output or folder)
        replayed = run(bundle, fresh, cfg=cfg, llm=planner, connect=SQLiteConnector if Path(bundle).is_file() else BundleConnector)
        check(planner.error is None, planner.error)
        check(len(turns) == planner.calls, "unused choices")
        usage = replayed["usage"]
        check(usage["mode"] == "replay" and usage["model_calls"] == 0, "unexpected inference")
        for key in ("tool_calls", "protocol_sha256", "planner_turns", "temperature"):
            check(usage[key] == recorded[key], f"usage differs for {key}")
        changed = {"usage", "remediation"}
        if pkg["diagnosis_status"] == "no_incident_detected":
            changed.update(("evidence", "timeline", "root_cause"))
            check(replayed["root_cause"]["claim"] == pkg["root_cause"]["claim"], "healthy claim differs")
        check({k:v for k,v in replayed.items() if k not in changed} ==
              {k:v for k,v in pkg.items() if k not in changed}, "diagnosis package differs")
        check(ledger_records(read(fresh / "ledger.json")) == ledger_records(ledger), "read results differ")
        for file in ("trace.json", "hypotheses.json"):
            fresh_data = read(fresh / file)
            if file == "trace.json":
                check([e["action"] for e in fresh_data[-2:]] == ["recommend", "human_gate"], "missing review")
                fresh_data = fresh_data[:-2]
            check(fresh_data == read(saved / file), f"{file} differs")
    return len(turns), recorded["tool_calls"]


def main():
    base = ROOT / "evidence"
    data = read(ROOT / "USAGE.json")
    check(data["runner_sha256"] == sha256((ROOT / "run_ollama_cpu_v6.py").read_bytes()).hexdigest(),
          "runner checksum differs")
    turns = reads = 0
    tags = ["clock", "case1", "case2", "case3", "case4"]
    check([row["tag"] for row in data["runs"]] == tags, "unexpected run list")
    for tag in tags:
        bundle = ROOT / "examples" / tag if tag == "clock" else base / "inputs" / tag
        n, m = replay(bundle, base / tag)
        turns += n
        reads += m
        print(f"PASS  {tag:<8s} {n:>2d} choices  {m:>2d} reads")
    check((turns, reads) == (data["totals"]["model_calls"], data["totals"]["reads"]), "run totals")
    print(f"Verified five saved investigations, {turns} choices and {reads} reads. No inference calls.")


if __name__ == "__main__":
    main()
