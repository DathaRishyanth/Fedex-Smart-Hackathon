"""Model call with no tools: typed fields out of untrusted text. Output is validated against a fixed shape."""
import hashlib, json
from pathlib import Path

PROMPT = Path(__file__).resolve().parents[2] / "prompts" / "reader_v1.md"

def spotlight(items):
    """items: [(id, text)]. Delimiter depends on the content, so text cannot forge it and runs repeat."""
    nonce = hashlib.sha256(json.dumps(items).encode()).hexdigest()[:16]
    blocks = [f"<<{nonce} item={i}>>\n{text.replace(' ', '^')}\n<<end {nonce}>>" for i, text in items]
    return nonce, "\n".join(blocks)

def read(llm, items, categories):
    """Returns (category or None, set of item ids). Returns None if the provider reads nothing."""
    ids = {i for i, _ in items}
    nonce, body = spotlight(items)
    system = f"{PROMPT.read_text(encoding='utf-8')}\nDelimiter: {nonce}\nAllowed categories: {', '.join(sorted(categories))}"
    reply = llm.complete("reader", system, body)
    if reply is None:
        return None
    data = json.loads(reply.strip().removeprefix("```json").removesuffix("```"))
    category = data.get("category")
    found = {i for i in data.get("instruction_items", []) if isinstance(i, str) and i in ids}
    return (category if category in categories else None), found
