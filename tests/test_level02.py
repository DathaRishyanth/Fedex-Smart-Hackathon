"""End-to-end reviewer and evidence policy checks. No production credentials needed."""
from pathlib import Path
import json
import pytest
from jsonschema import ValidationError
from agent.masking import mask_data
from agent.package.validate import CitationError, validate_citations, validate
from agent.pipeline import run
from agent.review import verify
from agent.remediation.propose import config_plan, git_plan
from demo import demo
from round2 import batch
from verify_submission import replay, read, ROOT


@pytest.mark.parametrize("key,kind", [("case1","investigate"),("case2","configuration"),
                                     ("case3","monitor"),("case4","configuration"),("clock","configuration")])
def test_cpu_policy(tmp_path,key,kind):
    base = ROOT/"evidence"
    bundle = ROOT/"examples"/key if key=="clock" else base/"inputs"/key
    replay(bundle,base/key,tmp_path)
    p=read(tmp_path/"package.json")
    r=p["remediation"]
    assert r["kind"] == kind and r["evidence_ids"]
    assert not set(r["evidence_ids"]) & {f["ledger_id"] for f in p["flagged_injections"]}
    assert p["usage"]["model_calls"]==0
    assert verify(tmp_path) in (tmp_path/"report.html").read_text(encoding="utf8")
    if key=="case2":
        assert "70 to 110" in r["proposed_change"] and "boundary" in r["validation_plan"]
    if key=="case1":
        assert not r["files_or_config"] and "110" not in r["proposed_change"]
    if key=="clock":
        assert "clock_ingress" in r["files_or_config"][0] and "offset_aware" in r["proposed_change"]
        assert "L0010" not in r["evidence_ids"]


@pytest.mark.parametrize("choice,reason",[("approve","evidence_supports_plan"),("reject","wrong_target"),
                                         ("request_more_investigation","missing_control")])
def test_decision_is_external_and_bound(tmp_path,choice,reason):
    run(ROOT/"scenarios_heldout/ho-01",tmp_path)
    snapshot = {f:f.read_bytes() for f in tmp_path.iterdir()}
    receipt=dict(review_sha256=verify(tmp_path),decision=choice,reviewer="QA",reason=reason,
                 status="NOT APPLIED",reviewed_at="2026-12-29T10:00:00.000Z")
    verify(tmp_path,receipt)
    assert all(f.read_bytes()==data for f,data in snapshot.items())
    for bad in (dict(status="APPLIED"),dict(command="restart"),dict(decision="run"),dict(reviewer="")):
        with pytest.raises(ValidationError):
            verify(tmp_path,{**receipt,**bad})
    p=read(tmp_path/"package.json")
    p["remediation"]["risk"]="Changed after review"
    (tmp_path/"package.json").write_text(json.dumps(p))
    with pytest.raises(ValueError,match="different investigation"):
        verify(tmp_path,receipt)


def test_evidence_and_gate_cannot_be_substituted(tmp_path):
    p=run(ROOT/"scenarios_heldout/ho-01",tmp_path)
    p["remediation"]["evidence_ids"]=["L9999"]
    with pytest.raises(CitationError):
        validate_citations(p,p["evidence"])
    with pytest.raises(ValidationError):
        validate("package",{**p,"decision":"approved"})
    rows=read(tmp_path/"ledger.json")
    rows[0]["content"]+="!"
    (tmp_path/"ledger.json").write_text(json.dumps(rows))
    with pytest.raises(ValueError,match="damaged"):
        verify(tmp_path)


@pytest.mark.parametrize("value",["[REDACTED]",None,"set","unknown","bad\nrestart",{"raw":"sensitive"}])
def test_missing_or_untrusted_prior_values(value):
    row={"component":"worker","data":{"resource":"spec","key":"limit","old":value,"new":4}}
    assert config_plan(row,"generic",{})
    assert "old_secret" not in str(mask_data({"key":"db.password","old":"old_secret","new":"new_secret"}))


def test_protected_resource_never_restores_grants():
    row={"component":"worker","data":{"resource":"iam","key":"role","old":"owner","new":"reader"}}
    out={}
    assert config_plan(row,"generic",out) is None
    assert out["kind"]=="access_review" and "to owner" not in out["proposed_change"]


def test_git_target_and_no_whole_revert():
    row={"component":"builder","data":{"repository":"org/repo","paths":["src/parse.py"],
          "commit":"abcd1234","diff":"- foo(x)\n+ bar(x)\n+ unrelated()"}}
    out={"prerequisites":[]}
    assert git_plan(row,out) is None
    assert "src/parse.py" in out["files_or_config"][0] and "org/repo" in out["proposed_change"]
    assert "unrelated()" not in out["proposed_change"] and "Revert commit" not in out["proposed_change"]


def test_sqlite_demo(tmp_path):
    demo(tmp_path/"demo",interval=0)
    assert read(tmp_path/"demo/package.json")["remediation"]["kind"]=="configuration"


def test_batch_isolated(tmp_path):
    with pytest.raises(ValueError):
        batch(ROOT/"examples"/"bad-output",ROOT/"examples")
    batch(tmp_path/"fresh",ROOT/"examples")
    assert len(read(tmp_path/"fresh/usage.json")["runs"])==1
    with pytest.raises(FileExistsError):
        batch(tmp_path/"fresh",ROOT/"examples")
