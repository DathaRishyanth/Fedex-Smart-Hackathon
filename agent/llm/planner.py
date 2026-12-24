"""Local, operator-selected tool-calling endpoint and state-bound offline replay."""
import http.client
import os
from pathlib import Path

from agent.guardrails.policy import local_inference
from agent.llm.base import LLM
from agent.planner.protocol import InvalidAction, PROMPT, TOOLS, VERSION, canonical, strict_json


class Planner(LLM):
    name = "planner"
    model = "in-process"
    estimated = False
    incomplete_usage = False
    temperature = None

    def decide(self, state, timeout, max_tokens):
        """Return a single {name, arguments} object. The controller counts attempts."""
        raise NotImplementedError


class LocalPlanner(Planner):
    name = "local"
    temperature = 0

    def __init__(self, model=None, port=None):
        super().__init__()
        self.model = model or os.environ.get("SIGNALTRACE_MODEL")
        self.port = int(port or os.environ.get("SIGNALTRACE_PORT", "11434"))
        if not self.model or len(self.model) > 160 or not 1024 <= self.port <= 65535:
            raise ValueError("Set SIGNALTRACE_MODEL or --model and use a local port (1024-65535). Use --llm none for the baseline.")

    def decide(self, state, timeout, max_tokens):
        payload = {"model": self.model, "temperature": self.temperature, "max_tokens": max_tokens,
                   "messages": [{"role": "system", "content": PROMPT},
                                {"role": "user", "content": canonical(state)}],
                   "tools": TOOLS, "stream": False}
        body = canonical(payload).encode()
        # No proxy, credentials, redirects, model-generated URL or hostname resolution.
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            with local_inference(self.port):
                conn.request("POST", "/v1/chat/completions", body, {"Content-Type": "application/json"})
                response = conn.getresponse()
                if response.status != 200:
                    raise OSError("inference unavailable")
                raw = response.read(65537)
            if len(raw) > 65536:
                raise InvalidAction("oversized response")
            data = strict_json(raw)
            usage = data.get("usage") or {}
            for key, field, size in (("input", "prompt_tokens", len(body)), ("output", "completion_tokens", len(raw))):
                count = usage.get(field)
                if type(count) is not int or count <= 0:
                    self.estimated = True
                    count = size  # conservative byte charge if the server omits usage
                self.tokens[key] += count
            choice, = data["choices"]
            if choice.get("finish_reason") in ("length", "content_filter"):
                raise InvalidAction("incomplete tool call")
            message = choice["message"]
            calls = message.get("tool_calls")
            if calls:
                if len(calls) != 1 or calls[0].get("type") != "function":
                    raise InvalidAction("use one tool call")
                fn = calls[0]["function"]
                return {"name": fn["name"], "arguments": strict_json(fn["arguments"])}
            return strict_json(message["content"])
        except Exception:
            self.incomplete_usage = True
            raise
        finally:
            conn.close()


class ReplayPlanner(Planner):
    """Replay sanitized accepted actions only on identical observed states."""
    name = "replay"
    model = "offline-replay"

    def __init__(self, path):
        super().__init__()
        path = Path(path)
        if path.stat().st_size > 8_000_000:
            raise ValueError("trace too large")
        events = strict_json(path.read_text(encoding="utf-8"))
        if any(e["action"] in ("planner_denied", "planner_error") for e in events):
            raise ValueError("cannot replay incomplete or denied turns")
        self.turns = iter(e for e in events if e["action"] == "planner_call")

    def decide(self, state, timeout, max_tokens):
        from agent.planner.protocol import digest
        turn = next(self.turns, None)
        if not turn or turn["state_hash"] != digest(state) or turn["protocol"] != VERSION:
            raise ValueError("state or protocol differs from recording")
        return turn["call"]


def select_planner(choice=None, model=None, replay=None):
    """Default to a local planner. The deterministic baseline requires an explicit flag."""
    if replay:
        if choice not in (None, "replay") or model:
            raise ValueError("replay cannot be combined with another model")
        return ReplayPlanner(replay)
    if choice in (None, "local"):
        return LocalPlanner(model)
    if choice != "none" or model:
        raise ValueError("supply --replay TRACE or use --llm local --model MODEL")
    return LLM()
