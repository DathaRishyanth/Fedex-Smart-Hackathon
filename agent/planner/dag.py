"""Evidence tasks with explicit dependencies. Ready tasks run in parallel; results are returned in a fixed order."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

@dataclass
class Task:
    id: str
    source: str
    params: dict
    deps: tuple = field(default=())

def execute(tasks, connector, budget):
    pending, done = {t.id: t for t in tasks}, {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        while pending:
            ready = sorted(k for k, t in pending.items() if set(t.deps) <= set(done))
            if not ready:
                raise ValueError("cycle or missing dependency in evidence plan")
            for _ in ready:
                budget.step()
            futures = {k: pool.submit(connector.query, pending[k].source, pending[k].params) for k in ready}
            for k in ready:
                done[k] = (pending.pop(k), futures[k].result())
    return done
