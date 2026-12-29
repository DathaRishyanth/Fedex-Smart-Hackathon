"""Pattern and field-name masking. Free-text names and addresses can still slip through."""
import re

def _luhn(match):
    digits = [int(c) for c in match.group() if c.isdigit()]
    total = sum(d if i % 2 == 0 else sum(divmod(d * 2, 10)) for i, d in enumerate(reversed(digits)))
    return "[CARD]" if total % 10 == 0 else match.group()

_SECRET_KEYS = r"password|passwd|secret|client_secret|private_key|token|access_token|refresh_token|api[_-]?key"
_PII_KEYS = r"full_name|first_name|last_name|customer_name|user_name|address|date_of_birth|dob|phone|email|ssn|actor|author"
_RULES = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*PRIVATE KEY-----|$)", re.S), "[PRIVATE_KEY]"),
    (re.compile(r"eyJ[\w-]+\.[\w-]+\.[\w-]+"), "[TOKEN]"),
    (re.compile(r"(?i)\b(bearer|basic)\s+[\w.~+/=-]{8,}"), r"\1 [TOKEN]"),
    (re.compile(r"\b(AKIA[0-9A-Z]{16}|AIza[\w-]{35}|ya29\.[\w-]+|sk-[\w-]{16,}|gh[pousr]_\w{20,}|xox[abp]-[\w-]+)"), "[TOKEN]"),
    (re.compile(rf"""(?i)\b({_SECRET_KEYS})(\\?["']?\s*[:=]\s*\\?["']?)(?!\[)[^\s"',}}\\;&]+"""), r"\1\2[SECRET]"),
    (re.compile(rf"""(?i)("(?:{_PII_KEYS})\\?"\s*:\s*\\?")(?!\[)[^"\\]+"""), r"\1[PERSONAL]"),
    (re.compile(r"(\w+://)[^/\s:@]+:[^/\s@]+@"), r"\1[CREDENTIALS]@"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL]"),
    (re.compile(r"(?<![\w.-])(?:\d[ -]?){13,19}(?<![ -])(?![\w.-])"), _luhn),
    (re.compile(r"(?<![\w.-])\d{3}-\d{2}-\d{4}(?![\w.-])"), "[SSN]"),
    (re.compile(r"(?<![\w.-])\d{4}[ -]\d{4}[ -]\d{4}(?![\w.-])"), "[NATIONAL_ID]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[TAX_ID]"),
    (re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])"), "[IP]"),
    (re.compile(r"(?<![\w.])(\+\d{1,3}[ -]?)?\d{10}(?![\w.])"), "[PHONE]"),
]

def mask(text: str) -> str:
    for pattern, repl in _RULES:
        text = pattern.sub(repl, text)
    return text


_SENSITIVE_FIELD = re.compile(rf"^(?:{_SECRET_KEYS}|{_PII_KEYS}|authorization|credential|tracking_id|tracking_number)$",re.I)
def mask_data(value):
    """Structured field redaction before serialization; preserve JSON structure."""
    if isinstance(value,dict):
        config_secret = isinstance(value.get('key'),str) and bool(_SENSITIVE_FIELD.search(value["key"]) or re.search(r"(?i)(?:password|passwd|token|secret|api[_-]?key|credential|private[_-]?key|authorization)", value["key"]))
        return {mask(str(k)): '[REDACTED]' if _SENSITIVE_FIELD.fullmatch(str(k)) or (config_secret and k in ('old','new','value')) else mask_data(v) for k,v in value.items()}
    if isinstance(value,list): return [mask_data(v) for v in value]
    if isinstance(value,str): return mask(value)
    return value
