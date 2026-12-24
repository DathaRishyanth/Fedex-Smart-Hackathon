"""One interface for model providers. Models never set confidence and never get tools."""
import json, os, urllib.request
from pathlib import Path
from agent.guardrails.policy import egress

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"

class LLM:
    """Base provider: no model. complete() returns None and callers use their rule-based path."""
    name = "none"

    def __init__(self):
        self.calls, self.tokens, self.models = 0, {"input": 0, "output": 0}, []

    def complete(self, role, system, user):
        return None

    def rerank(self, features):
        reply = self.complete("reasoner", (PROMPTS / "rerank_v1.md").read_text(encoding='utf-8'), json.dumps(features, sort_keys=True))
        return None if reply is None else json.loads(reply.strip().removeprefix("```json").removesuffix("```"))["order"]

    def _used(self, model):
        self.calls += 1
        if model not in self.models:
            self.models.append(model)

class FakeLLM(LLM):
    """Deterministic stand-in. reply(role, system, user) -> str or None."""
    name = "fake"

    def __init__(self, reply=None):
        super().__init__()
        self.reply = reply

    def complete(self, role, system, user):
        self._used("fake")
        if self.reply:
            return self.reply(role, system, user)
        if role == "reader":
            return '{"category": "unknown", "instruction_items": []}'
        return json.dumps({"order": [f["id"] for f in json.loads(user)]})

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class AnthropicLLM(LLM):
    """Not yet run against the live API. Temperature is omitted: current models reject non-default values."""
    name = "anthropic"
    HOST = "api.anthropic.com"

    def __init__(self, models):
        super().__init__()
        if os.environ.get("INCIDENT_AGENT_APPROVED_EGRESS") != "1":
            raise RuntimeError("External inference is disabled until the environment owner explicitly approves egress")
        self.by_role, self.key = models, os.environ.get(models["api_key_env"])
        if not self.key:
            raise RuntimeError(f"set {models['api_key_env']} or use --llm none")
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)

    def complete(self, role, system, user):
        if role == "reader":
            return None  # never send free-form incident text to an external service
        model = self.by_role[role]
        body = {"model": model, "max_tokens": 1000, "system": system, "messages": [{"role": "user", "content": user}]}
        request = urllib.request.Request(f"https://{self.HOST}/v1/messages", data=json.dumps(body).encode(),
                                         headers={"content-type": "application/json", "x-api-key": self.key,
                                                  "anthropic-version": "2023-06-01"})
        self._used(model)
        with egress(self.HOST), self.opener.open(request, timeout=60) as response:
            reply = json.load(response)
        for k in ("input", "output"):
            self.tokens[k] += reply["usage"][f"{k}_tokens"]
        return "".join(b.get("text", "") for b in reply["content"] if b["type"] == "text")

def make_llm(cfg, choice=None):
    choice = choice or cfg["llm"]
    if choice == "local":
        from agent.llm.planner import LocalPlanner
        return LocalPlanner()
    if choice == "anthropic":
        return AnthropicLLM(cfg["models"])
    return {"none": LLM, "fake": FakeLLM}[choice]()
