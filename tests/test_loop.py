import io, json, socket
from pathlib import Path
import pytest
from agent.guardrails.audit import AuditLog
from agent.guardrails.policy import WriteRefused, egress, read_only
from agent.llm.base import AnthropicLLM, FakeLLM
from agent.pipeline import load_config, run
from agent.planner.dag import Task, execute
from agent.budget import Budget

ROOT = Path(__file__).parents[1]
ALL = sorted((ROOT / "scenarios").iterdir()) + sorted((ROOT / "scenarios_heldout").iterdir())
TWO = ROOT / "scenarios_heldout" / "ho-01"  # two candidate changes

def reverse(role, system, user):
    if role == "reader":
        return '{"category": "unknown", "instruction_items": []}'
    return json.dumps({"order": [f["id"] for f in reversed(json.loads(user))]})

@pytest.mark.parametrize("bundle", ALL, ids=lambda p: p.name)
def test_claims_are_cited_and_order_independent(bundle, tmp_path):
    packages = [run(bundle, tmp_path / str(i), llm=llm) for i, llm in enumerate((None, FakeLLM(), FakeLLM(reverse)))]
    assert len({(p["root_cause"]["claim"], p["root_cause"]["confidence"]) for p in packages}) == 1
    rows = {r["id"] for r in json.loads((tmp_path / "0" / "ledger.json").read_text())}
    assert all(set(c["ledger_ids"]) <= rows for c in packages[0]["root_cause"]["causal_chain"])

def test_model_sees_no_untrusted_text_and_bad_reply_is_ignored(tmp_path):
    seen = []
    def garbage(role, system, user):
        if role == "reader":
            return "not json"
        seen.extend(json.loads(user))
        return '{"order": ["grant-owner"]}'
    package = run(TWO, tmp_path, llm=FakeLLM(garbage))
    assert "region_code" in package["root_cause"]["claim"]
    assert {k for f in seen for k in f} == {"id", "source", "hours_before_onset", "linked_to_error", "class_match", "upstream"}
    assert any(e["action"] == "rerank_failed" for e in json.loads((tmp_path / "trace.json").read_text()))

def test_history_never_changes_confidence(tmp_path):
    a = run(TWO, tmp_path / "a")["root_cause"]
    b = run(TWO, tmp_path / "b", history=[{"change_source": "config"}])["root_cause"]
    assert (a["claim"], a["confidence"]) == (b["claim"], b["confidence"])

def test_change_after_onset_is_rejected(tmp_path):
    run(ROOT / "scenarios_heldout" / "ho-03", tmp_path)
    statuses = [h["status"] for h in json.loads((tmp_path / "hypotheses.json").read_text())]
    assert "rejected" in statuses

def test_step_cap_inside_loop_is_reported(tmp_path):
    package = run(TWO, tmp_path, {**load_config(), "max_steps": 8})
    assert any("stopped early" in m for m in package["missing_evidence"])
    assert package["root_cause"]["claim"] == "not confirmed"

def test_planner_rejects_cycle():
    with pytest.raises(ValueError):
        execute([Task("a", "logs", {}, ("b",)), Task("b", "logs", {}, ("a",))], None, Budget(5, 5))

def test_egress_scope_allows_only_listed_host():
    with read_only(AuditLog()):
        with egress("api.anthropic.com"), pytest.raises(WriteRefused):
            socket.getaddrinfo("example.com", 443)
        with pytest.raises(WriteRefused):
            socket.getaddrinfo("api.anthropic.com", 443)

def test_anthropic_request_shape(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("INCIDENT_AGENT_APPROVED_EGRESS", "1")
    llm = AnthropicLLM(load_config()["models"])
    sent = {}
    def open_(request, timeout):
        sent.update(json.loads(request.data))
        return io.BytesIO(json.dumps({"content": [{"type": "text", "text": '{"order": ["c1"]}'}],
                                      "usage": {"input_tokens": 7, "output_tokens": 3}}).encode())
    llm.opener.open = open_
    assert llm.rerank([{"id": "c1"}]) == ["c1"] and llm.tokens == {"input": 7, "output": 3}
    assert "temperature" not in sent
