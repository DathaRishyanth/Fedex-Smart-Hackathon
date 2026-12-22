"""Best-effort redaction before reports or optional external calls leave the agent."""
import re

PATTERNS = [
    (r'(?i)(\b(?:api[_ -]?key|password|passwd|secret|token|authorization|credential)\s*[:=]\s*)(?:bearer\s+)?[^\s,;]+', r'\1[REDACTED]'),
    (r'(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+', 'Bearer [REDACTED]'),
    (r'\b(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{10,}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{30,})\b', '[REDACTED KEY]'),
    (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', '[REDACTED EMAIL]'),
    (r'(?<!\w)\+?\d[\d ()-]{8,16}\d(?!\w)', '[REDACTED NUMBER]'),
    (r'(?i)(\b(?:customer[_ -]?name|full[_ -]?name|street[_ -]?address|tracking[_ -]?(?:id|number))\s*[:=]\s*)[^\n,;]+', r'\1[REDACTED]'),
    (r'(?i)(://[^:/\s]+:)[^@\s]+@', r'\1[REDACTED]@'),
]

def redact(value):
    if isinstance(value,str):
        for pattern,replacement in PATTERNS: value=re.sub(pattern,replacement,value)
        return value
    if isinstance(value,list): return [redact(x) for x in value]
    if isinstance(value,dict): return {redact(k):redact(v) for k,v in value.items()}
    return value
