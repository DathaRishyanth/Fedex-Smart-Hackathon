import json
from functools import lru_cache
from pathlib import Path
import jsonschema

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"

class CitationError(ValueError):
    pass

@lru_cache
def _schema(name):
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding='utf-8'))

@lru_cache
def _validator(name):
    schema = _schema(name)
    cls = jsonschema.validators.validator_for(schema)
    cls.check_schema(schema)
    return cls(schema)

def validate(name, value):
    _validator(name).validate(value)

def validate_citations(package, ledger_ids):
    """Every claim must cite evidence, and every cited ID must exist in the ledger."""
    known = set(ledger_ids)
    rc = package["root_cause"]
    cited = list(package["evidence"])
    for link in rc["causal_chain"]:
        if not link.get("ledger_ids"):
            raise CitationError("claim without evidence: " + link.get("statement", ""))
        cited += link["ledger_ids"]
    cited += [f["ledger_id"] for f in package["flagged_injections"]]
    cited += [x["ledger_id"] for x in package.get("timeline", [])]
    cited += package.get("selected_alert_ids", []) + [i for g in package.get("alert_groups", []) for i in g]
    interpretation = package.get("model_interpretation")
    if interpretation and not any(link["statement"] == rc["claim"] and
                                  link["ledger_ids"] == interpretation["ledger_ids"] for link in rc["causal_chain"]):
        raise CitationError("interpretation is not tied to the selected claim")
    if "remediation" not in package or "evidence_ids" not in package["remediation"]:
        raise CitationError("missing recommendation evidence list")
    plan = package["remediation"]
    refs = set(plan["evidence_ids"])
    if refs & {r["ledger_id"] for r in package["flagged_injections"]} or refs - set(package["evidence"]):
        raise CitationError("uncited or quarantined remediation evidence")
    if plan["kind"] in ("code", "configuration", "access_review"):
        support = {i for c in rc["causal_chain"] if c["statement"] == rc["claim"] for i in c["ledger_ids"]}
        if (package["diagnosis_status"] != "likely_trigger" or not refs or not refs <= support
                or not plan["files_or_config"] or rc["confidence"] < 0.60):
            raise CitationError("unsupported intervention")
    unknown = sorted(set(cited) - known)
    if unknown:
        raise CitationError(f"unknown ledger IDs: {unknown}")
    if rc["claim"] != "not confirmed" and not rc["causal_chain"]:
        raise CitationError("root cause claimed with no causal chain")
