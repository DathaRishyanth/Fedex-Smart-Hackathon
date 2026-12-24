"""Structural tests of the CPU tools. No Ollama inference or accuracy claims."""
import json
import random
from pathlib import Path

import pytest
from jsonschema import Draft7Validator

import run_ollama_cpu_v6 as cpu
from agent.llm.planner import Planner
from agent.pipeline import load_config, run
from agent.planner.protocol import InvalidAction, canonical, check_call

CLOCK = Path(__file__).resolve().parents[1] / "examples" / "clock"


class Walk(Planner):
    """Generate varying, syntactically valid decisions to exercise menu reachability."""

    name = "simulated"

    def __init__(self, seed, preference, test_preference):
        super().__init__()
        self.rng = random.Random(seed)
        self.preference = preference
        self.test_preference = test_preference
        self.queries = set()
        self.probed = set()
        self.used = []

    def decide(self, state, timeout, max_tokens):
        messages, schema, menu, _ = cpu.plan_request(state)
        data = json.loads(messages[1]["content"])
        # Every citation must be grounded in model-visible, sanitized data.
        assert {r[0]: r[-1] for r in data["rows"]} == {r["id"]: r["data"] for r in state["untrusted_rows"]}
        assert self.queries.isdisjoint(menu["inspect"])
        names = data["actions"]
        if "assess" in names:
            case = state["hypotheses"][-1]
            ids = case["probe"]["ids"]
            evidence = "+".join(ids[:3]) if ids else "empty"
            finding = ("unresolved" if not ids else
                       "reject_conflict" if case["contradictions"] else "retain_signal")
            choice = {"assess": dict(id=case["id"], evidence=evidence, finding=finding)}
        elif "finish" in names and (self.preference != "read" or "inspect" not in names):
            hid = next(c["id"] for c in state["hypotheses"] if c["status"] == "supported")
            choice = {"finish": dict(id=hid, domain="generic")}
        elif "challenge" in names and ("inspect" not in names or self.preference == "test"
                                        or self.preference == "mix" and self.rng.random() < .5):
            path = self.rng.choice(list(menu["paths"]))
            ids = path.split(">")
            assert len(ids) == len(set(ids))
            groups = [b["properties"]["challenge"]["properties"]
                      for b in schema["oneOf"] if "challenge" in b["properties"]]
            options = [p for g in groups if path in g["path"]["enum"] for p in g["probe"]["enum"]]
            assert all((ids[0], p.split("/")[0]) not in self.probed for p in options)
            probe = next((p for p in options if p.startswith(self.test_preference)), self.rng.choice(options))
            self.probed.add((ids[0], probe.split("/")[0]))
            refute = cpu.counterexamples(menu["probes"][probe]["window"])[0]
            choice = {"challenge": dict(path=path, probe=probe, relation="other_link", refute_if=refute)}
        elif "inspect" in names:
            target = self.rng.choice(list(menu["inspect"]))
            self.queries.add(target)
            choice = {"inspect": dict(target=target, intent="origin")}
        else:
            choice = {"abstain": dict(missing="coverage")}
        self.used.append(next(iter(choice)))
        return cpu.decode_action(canonical(choice), schema, menu)


@pytest.mark.parametrize("preference", ["read", "test", "mix"])
@pytest.mark.parametrize("probe", ["runs/N0/before", "logs", "random"])
def test_varied_orders_reach_the_configuration(tmp_path, preference, probe):
    for seed in range(10):
        sim = Walk(seed, preference, probe)
        out = tmp_path / str(seed)
        result = run(CLOCK, out, {**load_config(), "max_state_bytes": 7200}, llm=sim)
        assert result["diagnosis_status"] == "likely_trigger"
        assert result["first_affected_component"] == "slot_assigner"
        assert result["suspected_cause_component"] == "clock_ingress"
        assert "config on clock_ingress" in result["root_cause"]["claim"]
        assert result["decision"] == "pending_human_approval"
        assert result["remediation"]["status"] == "NOT APPLIED"
        events = json.loads((out / "trace.json").read_text(encoding="utf-8"))
        assert not any(e["action"] in ("planner_denied", "planner_error") for e in events)
        assert len(sim.used) == sim.calls <= 14


def repeated_error_state():
    return {
        "turns_left": 8, "hypotheses": [], "feedback": "", "classes": ["generic"],
        "hint": {"domain": "generic"}, "onset": "2026-08-18T07:00:00Z",
        "detected_at": "2026-08-18T07:10:00Z", "available_sources": ["runs", "logs", "config", "source_data"],
        "nodes": {"N0": {"relation": "first", "feeds": []}, "N1": {"relation": "upstream", "feeds": ["N0"]},
                  "N2": {"relation": "downstream", "feeds": []}},
        "reads": [dict(source="logs", node="N0", window="recent", page=0, ids=["L0024", "L0049"],
                       more=False, matched=2, quarantined=0)],
        "untrusted_rows": [dict(id=lid, node="N0", source="logs", ts=f"2026-08-18T{hour}:00:00Z",
                                symptom=hour == "07", data={"message": "Watermark expired", "severity": "ERROR"})
                           for lid, hour in [("L0024", "04"), ("L0049", "07")]]
    }


def test_recurring_error_does_not_reopen_time_slice_loop():
    state = repeated_error_state()
    _, schema, menu, _ = cpu.plan_request(state)
    assert "L0024>L0049" not in menu["paths"]
    assert {q["source"] for q in menu["inspect"].values()} == {"config", "source_data"}
    assert all(q["node"] != "N2" for q in menu["inspect"].values())
    for window in ("before", "between", "incident"):
        obj = {"challenge": dict(path="L0024>L0049", probe=f"logs/N0/{window}",
                                 relation="other_link", refute_if="prior_failure")}
        assert not Draft7Validator(schema).is_valid(obj)
        with pytest.raises(InvalidAction):
            cpu.decode_action(canonical(obj), schema, menu)


def test_partial_page_only_advances_on_more():
    state = repeated_error_state()
    r = state["reads"][0]
    r.update(window="wide", more=True)
    assert "logs/N0/wide/1" in cpu.read_targets(state)
    r["more"] = False
    assert all(not k.startswith("logs/N0/") for k in cpu.read_targets(state))


def test_empty_probe_cannot_be_promoted():
    state = repeated_error_state()
    state["hypotheses"].append(dict(id="H1", trigger="L0024", symptom="L0049", status="open",
                                     hypothesis="A possible earlier change.", finding="awaiting test",
                                     contradictions=[], probe={"ids": []}))
    _, schema, menu, _ = cpu.plan_request(state)
    obj = {"assess": dict(id="H1", evidence="empty", finding="retain_signal")}
    with pytest.raises(InvalidAction):
        cpu.decode_action(canonical(obj), schema, menu)
    obj["assess"]["finding"] = "unresolved"
    name, args = check_call(cpu.decode_action(canonical(obj), schema, menu))
    assert name == "assess" and args["evidence"] == []


def test_unrelated_conditions_remain_available():
    state = repeated_error_state()
    state["available_sources"] = ["config", "metrics", "runs", "logs"]
    state["untrusted_rows"] += [
        dict(id="L0097", node="N0", source="config", ts="2026-08-18T01:01:00Z",
             symptom=False, data={"key": "watermark", "old": 12, "new": 42}),
        dict(id="L0098", node="N0", source="orchestrator", ts="2026-08-18T00:10:00Z",
             symptom=False, data={"state": "failed", "detail": "watermark delay"})
    ]
    state["available_sources"].append("orchestrator")
    state["reads"].append(dict(source="config", node="N0", window="wide", page=0, ids=["L0097"],
                               more=False, matched=1, quarantined=0))
    _, _, menu, _ = cpu.plan_request(state)
    assert {"L0097>L0049", "L0098>L0049"} <= set(menu["paths"])
