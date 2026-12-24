"""Bounded, on-demand reads and a separate view of what the planner actually saw."""
from datetime import timedelta
import re

from agent.connectors.base import Record
from agent.masking import mask_data
from agent.planner.protocol import InvalidAction, canonical
from agent.reader.injection import sanitize
from agent.triage.triage import parse_ts


def clean_record(r, lid, flags):
    # Sanitize dictionary keys as well as values. Preserve detector semantics for suffix attacks.
    clean, hit = sanitize(mask_data(r.data))
    if hit or sanitize(r.component)[1]:
        flags[lid] = "instruction-like text in retrieved evidence, excluded from model context"
    return Record(r.source, r.ts, r.component, clean)


def values(obj):
    if isinstance(obj, dict):
        for item in obj.values():
            yield from values(item)
    elif isinstance(obj, list):
        for item in obj:
            yield from values(item)
    elif type(obj) in (str, float, int):
        yield str(obj)


def compact(data, limit=650):
    # Never expose a partial JSON document as structured data.
    if len(canonical(data)) <= limit:
        return data
    view = {"_clipped": True}
    for key in sorted(data, key=lambda k: (k not in ("message", "diff", "key", "detail", "name", "value"), k)):
        value = data[key]
        if isinstance(value, str):
            value = value[:300]
        if len(canonical({**view, key: value})) <= limit:
            view[key] = value
    return view


class Evidence:
    def __init__(self, ctx):
        self.ctx = ctx
        self.first = ctx["component"]
        self.onset = parse_ts(ctx["onset"])
        self.end = parse_ts(ctx["manifest"]["detected_at"])
        self.sources = sorted(ctx["manifest"]["sources"])
        self.rows = dict(ctx["items"])
        self.visible = {}
        self.reads = []
        graph = ctx["lineage"]
        self.parents = graph.ancestors(self.first)
        names = [self.first, *sorted(self.parents), *sorted(graph.descendants(self.first) - self.parents)]
        self.nodes = {f"N{i}": name for i, name in enumerate(names[:32])}
        self.alias = {name: node for node, name in self.nodes.items()}
        self.symptoms = {i for _, i, _ in ctx["symptoms"][self.first]}
        self.seed = []
        # Preserve variety even with many repeated metrics.
        ids = sorted(self.symptoms, key=lambda i: (self.rows[i].source == "metrics", i))
        for lid in ids:
            if len(self.seed) >= 6:
                break
            if lid not in ctx["flagged"]:
                self.show(lid)
                self.seed.append(lid)
        for lid, r in ctx["alerts"][-2:]:
            if r.component in self.alias and lid not in ctx["flagged"]:
                self.show(lid)
                self.seed.append(lid)

    def topology(self):
        graph = self.ctx["lineage"]
        return {node: {"relation": "first" if node == "N0" else "upstream" if name in self.parents else "downstream",
                       "feeds": sorted(self.alias[c] for c in graph.down.get(name, ()) if c in self.alias)}
                for node, name in self.nodes.items()}

    def show(self, lid):
        r = self.rows[lid]
        self.visible[lid] = {"id": lid, "source": r.source, "node": self.alias[r.component],
                             "ts": r.ts, "data": compact(r.data), "symptom": lid in self.symptoms}

    def proof(self, proof, displayed):
        lid, quote = proof["id"], proof["quote"]
        if lid not in displayed or lid in self.ctx["flagged"]:
            raise InvalidAction("citation must be a visible unflagged row")
        if not any(quote in v for v in values(self.visible[lid]["data"])) or not re.search(r"\w", quote):
            raise InvalidAction("quote must be exact text from a visible scalar value")
        return self.rows[lid]

    def bounds(self, window, trigger):
        cfg = self.ctx["cfg"]
        low = self.onset - timedelta(hours=cfg["lookback_expanded_hours"])
        tick = timedelta(microseconds=1)
        if window == "before":
            return low, parse_ts(trigger.ts) - tick
        if window == "between":
            return parse_ts(trigger.ts), self.onset - tick
        if window == "baseline":
            return low, self.onset - tick
        if window == "recent":
            return self.onset - timedelta(hours=cfg["change_lookback_hours"]), self.end
        return (self.onset if window == "incident" else low), self.end

    def read(self, query, trigger=None):
        source, node = query["source"], query["node"]
        if source not in self.sources or node not in self.nodes:
            raise InvalidAction("select a listed source and node")
        start, end = self.bounds(query["window"], trigger)
        if start > end:
            raise InvalidAction("empty time window")
        utc = lambda dt: dt.isoformat().replace("+00:00", "Z")
        params = {"component": self.nodes[node], "since": utc(start), "until": utc(end)}
        self.ctx["budget"].step()
        records = self.ctx["connector"].query(source, params)
        page = query.get("page", 0)
        ids = []
        # Both adapters return ascending event time. Do not treat a page as complete history.
        end_index = max(0, len(records) - page * 5)
        for r in reversed(records[max(0, end_index - 5):end_index]):
            if r.source != source or r.component != self.nodes[node] or not start <= parse_ts(r.ts) <= end:
                raise InvalidAction("adapter returned an out-of-scope record")
            lid = self.ctx["ledger"].add(r, {"source": source, "params": params})
            sanitized = clean_record(r, lid, self.ctx["flagged"])
            if lid not in self.rows:
                self.rows[lid] = sanitized
                self.ctx["items"].append((lid, sanitized))
            if lid not in self.ctx["flagged"]:
                self.show(lid)
            ids.append(lid)
        result = {"source": source, "node": node, "window": query["window"], "page": page,
                  "matched": len(records), "more": len(records) > (page + 1) * 5,
                  "ids": [i for i in ids if i in self.visible], "quarantined": len([i for i in ids if i not in self.visible])}
        self.ctx["trace"].add("planner_read", params=params, ledger_ids=ids, result=result)
        self.reads.append(result)
        return result
