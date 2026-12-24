import json, time
from agent.masking import mask

class AuditLog:
    """Append-only. The file handle is opened before the read-only guard is switched on."""
    def __init__(self, path=None):
        self.entries = []
        self._fh = open(path, "a", encoding="utf-8") if path else None

    def log(self, action, target, allowed):
        entry = {"t": time.time(), "action": action, "target": mask(str(target))[:300], "allowed": allowed}
        self.entries.append(entry)
        if self._fh:
            self._fh.write(json.dumps(entry) + "\n")
            self._fh.flush()

    def close(self):
        if self._fh:
            self._fh.close()
