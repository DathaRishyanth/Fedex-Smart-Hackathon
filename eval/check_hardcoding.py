"""Check code, prompts and configuration for identifiers and messages from the fixtures."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GENERIC = {"step started", "cache warmup failed"}


def forbidden():
    out = set()
    for b in [*(ROOT / "scenarios").iterdir(), *(ROOT / "scenarios_heldout").iterdir()]:
        manifest = json.loads((b / "manifest.json").read_text(encoding="utf-8"))
        out |= {b.name, manifest["incident_id"]}
        for f in b.glob("*.jsonl"):
            for line in f.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                out |= {r["component"], r.get("commit"), r.get("message") if f.stem == "logs" else None}
                out |= set(r.get("inputs", [])) | set(r.get("outputs", []))
    return {s for s in out if s and s not in GENERIC}


def main():
    bad = sorted(forbidden())
    files = sorted(
        p for d in ("agent", "playbooks", "config", "schemas", "prompts")
        for p in (ROOT / d).rglob("*") if p.suffix in (".py", ".json", ".md")
    )
    files.append(ROOT / "run_ollama_cpu_v6.py")
    hits = []
    for path in files:
        text = path.read_text(encoding="utf-8").lower()
        hits.extend((str(path.relative_to(ROOT)), s) for s in bad if s.lower() in text)
    print("hard-coding check:", hits or "clean", f"({len(bad)} strings, {len(files)} files)")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
