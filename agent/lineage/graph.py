"""Dependencies come only from run metadata. Never inferred."""

class Lineage:
    def __init__(self, runs):
        self.inputs, self.outputs = {}, {}
        for r in runs:
            self.inputs.setdefault(r.component, set()).update(r.data.get("inputs", []))
            self.outputs.setdefault(r.component, set()).update(r.data.get("outputs", []))
        self.down = {a: {b for b in self.inputs if b != a and self.outputs[a] & self.inputs[b]} for a in self.outputs}
        self.up = {a: {b for b in self.down if a in self.down[b]} for a in self.down}

    def _walk(self, start, edges):
        seen, stack = set(), [start]
        while stack:
            for n in edges.get(stack.pop(), ()):
                if n not in seen and n != start:
                    seen.add(n)
                    stack.append(n)
        return seen

    def descendants(self, node):
        return self._walk(node, self.down)

    def ancestors(self, node):
        return self._walk(node, self.up)

    def connected(self, a, b):
        both = {k: self.down.get(k, set()) | self.up.get(k, set()) for k in self.down}
        return a == b or b in self._walk(a, both)
