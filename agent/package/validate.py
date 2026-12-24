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
    unknown = sorted(set(cited) - known)
    if unknown:
        raise CitationError(f"unknown ledger IDs: {unknown}")
    if rc["claim"] != "not confirmed" and not rc["causal_chain"]:
        raise CitationError("root cause claimed with no causal chain")
