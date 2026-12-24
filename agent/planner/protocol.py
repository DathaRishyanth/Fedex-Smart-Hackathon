"""One validated function invocation per turn. No model-supplied executable parameters."""
import hashlib
import json
from pathlib import Path

from jsonschema import Draft7Validator

from agent.connectors.base import SOURCES

PROMPT = (Path(__file__).resolve().parents[2] / "prompts/planner_v1.md").read_text(encoding="utf-8")


class InvalidAction(ValueError):
    """Only fixed protocol errors (never raw model output) are sent back to the model."""


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def strict_json(raw):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise InvalidAction("duplicate JSON property")
        return result

    def reject(_):
        raise InvalidAction("non-finite number")

    return json.loads(raw, object_pairs_hook=unique, parse_constant=reject)


def fields(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def choices(*values):
    return {"type": "string", "enum": list(values)}


def text(limit=280):
    return {"type": "string", "minLength": 1, "maxLength": limit, "pattern": r"\S"}


def tool(name, description, **params):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": fields(**params)}}


PROOF = fields(id={"type": "string", "pattern": "^L[0-9]{4,8}$"}, quote=text(180))
HID = {"type": "string", "pattern": "^H[1-9][0-9]?$"}
NODE = {"type": "string", "pattern": "^N[0-9]{1,3}$"}
PROBE = fields(source=choices("logs", "runs", "metrics", "orchestrator", "source_data", "config", "git"),
               node=NODE, window=choices("before", "between", "incident", "wide"))
TOOLS = [
    tool("inspect", "Read actual records. Page starts at 0, newest first. Ask a specific question.",
         source=choices(*SOURCES), node=NODE, window=choices("incident", "recent", "wide", "baseline"),
         page={"type": "integer", "minimum": 0, "maximum": 8}, question=text()),
    tool("challenge", "Open one causal hypothesis and execute a test that could disprove it.",
         hypothesis=text(), trigger=PROOF, symptom=PROOF, bridge={"type": "array", "items": PROOF, "maxItems": 1},
         falsifier=text(), probe=PROBE),
    tool("assess", "Interpret a pending test. Cite only its returned rows. Use [] for an empty result.",
         id=HID, outcome=choices("retain", "reject", "unresolved"), interpretation=text(),
         evidence={"type": "array", "items": PROOF, "maxItems": 3, "uniqueItems": True}),
    tool("finish", "Select a tested supported hypothesis and the best fitting playbook class.",
         id=HID, domain=text(64)),
    tool("proximate", "Report a directly observed error when the trigger is unknown after investigation.",
         symptom=PROOF, missing=text()),
    tool("abstain", "Stop with insufficient evidence and specify the missing observation.", missing=text()),
]
VALIDATORS = {t["function"]["name"]: Draft7Validator(t["function"]["parameters"]) for t in TOOLS}
VERSION = digest([PROMPT, TOOLS])


def check_call(call):
    if not isinstance(call, dict) or set(call) != {"name", "arguments"} or not isinstance(call["name"], str):
        raise InvalidAction("expected exactly one function name and arguments")
    validator = VALIDATORS.get(call["name"])
    if not validator or not validator.is_valid(call["arguments"]):
        raise InvalidAction("unknown function or invalid arguments, check the tool schema")
    if any(0xD800 <= ord(c) <= 0xDFFF for c in json.dumps(call, ensure_ascii=False)):
        raise InvalidAction("invalid Unicode")
    if call["name"] == "inspect":
        if type(call["arguments"]["page"]) is not int:
            raise InvalidAction("page must be an integer")
    if len(canonical(call)) > 6000:
        raise InvalidAction("oversized action")
    return call["name"], call["arguments"]
