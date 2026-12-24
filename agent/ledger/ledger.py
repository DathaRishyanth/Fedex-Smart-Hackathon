import hashlib, json
from datetime import datetime, timezone
from agent.masking import mask_data
from agent.package.validate import validate

class Ledger:
    def __init__(self):
        self.rows = []
        self._seen = {}

    def add(self, record, query):
        content = json.dumps(mask_data(record.__dict__), sort_keys=True)
        if content in self._seen:
            return self._seen[content]
        row = {"id": f"L{len(self.rows) + 1:04d}", "source": record.source, "query": mask_data(query),
               "timestamp": datetime.now(timezone.utc).isoformat(),
               "sha256": hashlib.sha256(content.encode()).hexdigest(), "content": content}
        validate("ledger_row", row)
        self.rows.append(row)
        self._seen[content] = row["id"]
        return row["id"]
