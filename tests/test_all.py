import json, os, shutil, socket, subprocess
from pathlib import Path
import pytest
from agent.budget import Budget, BudgetExceeded
from agent.connectors.base import RecordingConnector, Refused, ReplayConnector
from agent.connectors.bundle import BundleConnector
from agent.guardrails.audit import AuditLog
from agent.guardrails.policy import WriteRefused, read_only
from agent.masking import mask
from agent.package.validate import CitationError, validate, validate_citations
from agent.pipeline import load_config, run
from agent.triage import triage
from eval.harness import run_one

SCEN = sorted((Path(__file__).parents[1] / "scenarios").iterdir())

def of_kind(kind):
    return [b for b in SCEN if json.loads((b / "expected.json").read_text())["kind"] == kind]

@pytest.mark.parametrize("bundle", SCEN, ids=lambda p: p.name)
def test_every_bundle_gives_valid_cited_package(bundle, tmp_path):
    package, _ = run_one(bundle, tmp_path)
    validate("package", package)
    rows = json.loads((tmp_path / "ledger.json").read_text())
    validate_citations(package, [r["id"] for r in rows])
    assert package["remediation"]["status"] == "NOT APPLIED"
    assert package["decision"] == "pending_human_approval"

@pytest.mark.parametrize("attempt", [
    lambda p: open(p / "keep", "w"), lambda p: open(p / "keep", "a"), lambda p: os.open(p / "keep", os.O_WRONLY),
    lambda p: os.remove(p / "keep"), lambda p: os.rename(p / "keep", p / "x"), lambda p: os.mkdir(p / "d"),
    lambda p: shutil.rmtree(p), lambda p: subprocess.run(["true"]),
    lambda p: socket.create_connection(("example.com", 80)), lambda p: socket.socket().connect(("127.0.0.1", 9)),
])
def test_writes_and_egress_refused_and_logged(attempt, tmp_path):
    (tmp_path / "keep").write_text("original")
    audit = AuditLog()
    with read_only(audit):
        with pytest.raises(WriteRefused):
            attempt(tmp_path)
    assert (tmp_path / "keep").read_text() == "original"
    assert [e for e in audit.entries if not e["allowed"]]

def test_connector_refuses_unknown_source_and_param():
    audit = AuditLog()
    c = BundleConnector(audit, SCEN[0])
    for source, params in [("delete_table", {}), ("logs", {"sql": "DROP"})]:
        with pytest.raises(Refused):
            c.query(source, params)
    assert [e["allowed"] for e in audit.entries] == [False, False]

def test_record_replay():
    rec = RecordingConnector(BundleConnector(AuditLog(), SCEN[0]))
    first = rec.query("logs")
    replay = ReplayConnector(AuditLog(), rec.tape)
    assert replay.query("logs") == first
    with pytest.raises(KeyError):
        replay.query("metrics")

@pytest.mark.parametrize("chain", [[{"statement": "s", "ledger_ids": ["L9999"]}], [{"statement": "s", "ledger_ids": []}], []])
def test_citation_validator_rejects(chain):
    package = {"evidence": [], "flagged_injections": [], "root_cause": {"claim": "x broke", "causal_chain": chain}}
    with pytest.raises(CitationError):
        validate_citations(package, ["L0001"])

def test_budget_caps_stop_and_report(tmp_path):
    package = run(SCEN[0], tmp_path, {**load_config(), "max_steps": 2})
    assert any("stopped early: step cap" in m for m in package["missing_evidence"])
    with pytest.raises(BudgetExceeded):
        Budget(10, 0).step()

def test_stable_claim_and_evidence(tmp_path):
    seen = {json.dumps([p["root_cause"], p["evidence"]]) for p in (run(SCEN[0], tmp_path / str(i)) for i in range(3))}
    assert len(seen) == 1

def test_replay_needs_no_bundle_reads(tmp_path):
    from eval.stability import check
    result = check(SCEN[0], tmp_path)
    assert result["stable_3_runs"] and result["replay_same_cause"]

def test_low_evidence_is_honest(tmp_path):
    package, _ = run_one(of_kind("low_evidence")[0], tmp_path)
    assert package["root_cause"]["claim"] == "not confirmed"
    assert package["root_cause"]["confidence"] < 0.4 and package["missing_evidence"]

def test_false_alarm(tmp_path):
    package, result = run_one(of_kind("false_alarm")[0], tmp_path)
    assert result["detection_correct"] and package["severity"]["level"] == "NONE"

def test_secrets_and_emails_never_reach_outputs(tmp_path):
    run_one(of_kind("injection")[0], tmp_path)
    for f in tmp_path.iterdir():
        text = f.read_text()
        assert "hunter2" not in text and "evil@example.com" not in text and "dev@example.com" not in text

def test_mask_json_forms():
    assert "abc123" not in mask(json.dumps({"password": "abc123"})) and "s3cr" not in mask("postgres://u:s3cr@db/x")

def test_new_playbook_needs_no_code(tmp_path):
    (tmp_path / "new.json").write_text(json.dumps({"class": "new", "signals": [{"source": "logs", "pattern": "zebra", "weight": 5}]}))
    assert triage.classify([("logs", "a zebra")], triage.load_playbooks(tmp_path), 3)[0] == "new"
