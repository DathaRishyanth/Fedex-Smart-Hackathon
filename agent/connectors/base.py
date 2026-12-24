import json, threading
from dataclasses import dataclass

SOURCES = ("alerts", "logs", "metrics", "runs", "orchestrator", "git", "config", "source_data", "history")
PARAMS = {"component", "since", "until", "limit"}

@dataclass(frozen=True)
class Record:
    source: str
    ts: str
    component: str
    data: dict

class Refused(PermissionError):
    pass

class Connector:
    """The only tool surface. It has a single read verb."""
    def __init__(self, audit):
        self.audit = audit
        self.calls = 0
        self._lock = threading.Lock()

    def query(self, source: str, params: dict | None = None) -> list[Record]:
        params = dict(params or {})
        ok = source in SOURCES and set(params) <= PARAMS
        self.audit.log("query", f"{source} {params}", allowed=ok)
        if not ok:
            raise Refused(f"not an allowed read: {source} {sorted(params)}")
        with self._lock:
            self.calls += 1
        return self._fetch(source, params)

    def _fetch(self, source, params):
        raise NotImplementedError

class RecordingConnector(Connector):
    def __init__(self, inner):
        super().__init__(inner.audit)
        self.inner, self.tape = inner, {}
        self.manifest = getattr(inner, "manifest", None)

    def _fetch(self, source, params):
        records = self.inner._fetch(source, params)
        self.tape[_key(source, params)] = [r.__dict__ for r in records]
        return records

class ReplayConnector(Connector):
    def __init__(self, audit, tape, manifest=None):
        super().__init__(audit)
        self.tape, self.manifest = tape, manifest

    def _fetch(self, source, params):
        return [Record(**r) for r in self.tape[_key(source, params)]]  # KeyError: query was never recorded

def _key(source, params):
    return json.dumps([source, params], sort_keys=True)
