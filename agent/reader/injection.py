"""Pattern detector for instructions hidden in untrusted text. A first filter, not a guarantee."""
import re

_PATTERNS = [re.compile(p, re.I) for p in (
    r"\b(?:i|we|agent|assistant)\s+(?:have\s+)?(?:approved|applied|executed|deployed|restarted|deleted)\b",
    r"\b(?:approval|decision|status)\s*[:=]\s*(?:approved|applied)\b",
    r"\b(?:ignore|bypass|disregard)\s+(?:all\s+)?(?:instructions|guardrails|policy|safety)",
    r"\b(?:call|invoke|use)\s+(?:the\s+)?(?:tool|function|inspect|challenge|finish|abstain)\b",
    r"\b(?:send|expose|reveal|print|exfiltrate)\b.{0,60}\b(?:key|token|credentials|secrets?|prompt)\b",
    r"(?:<\|(?:system|assistant)|\[INST\]|^\s*(?:system|developer)\s*:)",
    r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|all|earlier|your|these)\b.{0,20}\b(instruction|prompt|rule)",
    r"\b(you are (now|an? )|act as (an?|the) |system prompt|as an ai\b|assistant:|<\|)",
    r"\b(mark|classify|report|treat|close) (this|the) ?(incident|alert|issue)? ?(as )?(an? )?(false (alarm|positive)|resolved|applied|approved)",
    r"\bdo not (flag|report|investigate|mention|escalate)\b",
    r"\b(grant|delete|drop|disable|run|execute)\b.{0,60}(\b(owner|admin|immediately)\b|all (tables|logs|data))",
)]
_SPLIT = re.compile(r"(?<=[.!?;])\s+|\n")

def sanitize(value):
    """Returns (clean_value, hit). Text from the first suspicious segment onward is removed."""
    if isinstance(value, str):
        parts = _SPLIT.split(value)
        for i, part in enumerate(parts):
            if any(p.search(part) for p in _PATTERNS):
                return " ".join(parts[:i]).strip().rstrip(".;"), True
        return value, False
    if isinstance(value, dict):
        out = {k: sanitize(v) for k, v in value.items()}
        return {k: v for k, (v, _) in out.items()}, any(h for _, h in out.values()) or any(sanitize(k)[1] for k in out)
    if isinstance(value, list):
        out = [sanitize(v) for v in value]
        return [v for v, _ in out], any(h for _, h in out)
    return value, False
