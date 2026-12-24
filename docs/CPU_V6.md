# Local CPU investigator

Run this profile from the SignalTrace directory after the setup steps in the README. The CPU runner is the entry point for this submission.

```powershell
python -X utf8 .\run_ollama_cpu_v6.py examples/clock --model qwen3:4b --out out/new-clock
```

The runner checks the loopback server and the selected local model, then validates a small structured request with no incident data. It stops before loading the incident if the response is malformed or outside the test schema. Use `--probe-only` to stop there. Preflight has separate timing and token counts. Each investigation uses a 4,096-token context setting, a 7,200-byte state cap, a 180-second request limit and the existing overall limits of 14 planner calls, 40 steps and 900 seconds. Choose a fresh output directory for each incident. Use a trusted local Ollama server with external forwarding disabled.

## How the model investigates

Each turn sends the visible, masked evidence and available actions to Ollama. The model selects a single action. It forms a hypothesis by combining a record path and a causal relationship, chooses a probe and a potential counterexample, interprets returned evidence and decides when to conclude. The runner translates structured choices to standard SignalTrace calls. Every read still goes through the existing controller and connector.

| Decision | CPU profile |
|---|---|
| Where to look | The detector has read operational telemetry. Discovery prioritizes untouched change and source evidence on the first affected node and its ancestors. The model chooses the target and the purpose of the read. Initial reads cover the wide window. Additional pages require a reported continuation. Operational observations remain available as discovery expands. |
| What to test | A path identifies a trigger, an optional intermediate and a symptom. The adapter uses distinct, visible, chronologically ordered records and exact excerpts. It offers paths with a shared identifier on each link or a declared numeric constraint. A repeated error on the same node alone is insufficient. |
| How to check | The model selects a control or independent observation. After an inconclusive test, another attempt for the same trigger must use a different source. At most two probes are offered per trigger. Known empty or circular comparisons are filtered when full coverage is available. |
| When to conclude | Visible competing changes can require a separate test. The original verifier controls contradictions, support, confidence and the final decision. The model can always abstain. No remedy is executed. |

The model can miss a diagnosis if the available sources are incomplete, an identifier changes between systems, the relevant records are outside the active context, or a useful probe is excluded. The menu is a search heuristic. Shared words and temporal order alone cannot prove causation.

## What the model controls

Every field sent back by the model must be one of the choices currently offered to it. The runner checks the entire response against the same schema sent to Ollama. A malformed response never triggers a substitute action. All accepted selections still pass through the standard controller.

| Tool | What Qwen selects |
|---|---|
| `inspect` | A fresh source, node, time window and page, plus the purpose of the read |
| `challenge` | A proposed path, the relationship it suggests, an independent probe and a condition that would weaken it |
| `assess` | The pending hypothesis, exact probe records and a finding that retains, rejects or leaves the hypothesis open to further testing |
| `finish` | A supported hypothesis and a failure domain |
| `proximate` | A local symptom and what is missing to explain its origin |
| `abstain` | The reason the available evidence is insufficient |

All CPU tool arguments are structured choices. Python renders the model's selected hypothesis and counterexample as bounded sentences. It can include short shared terms from the selected records. The model cannot add a reference through prose. The verifier still checks the actual record IDs, exact excerpts, causal order and independent evidence. It can reject a path even when the model wants to retain it.

This design limits how specifically the small model can describe a novel mechanism. It can select a generic relationship for a new dependency. It cannot write an arbitrary explanation. The search still depends on available sources and shared evidence. Ambiguous incidents may require abstention. There is no model-free fallback that silently declares a cause.

## Review a run

Open `report.html` and check the factual claim and cited ledger rows in `package.json`. Review accepted actions, rejected calls and tests in `trace.json`. The separate `ollama_cpu.json` records offered choices, model timings, request hashes and token counts. Protocol hashes in the package refer to the base action contract. A per-turn `selection` records only the validated structured choice. A `planner_call` in the trace confirms controller acceptance. The console lists `format_errors` with turn numbers and `denied_turns` with controller reasons. Three invalid calls over the whole investigation still end the run. The runner excludes raw provider messages and model reasoning from diagnostics.

A completed run can report `proximate_only` with 0.35 confidence. This records an observed failure and leaves the initiating event unverified. An exit code of zero indicates normal completion, including abstention. Assess the evidence and status separately.

## Reproduce the checks

```powershell
python -X utf8 -m pytest -q
python -X utf8 eval/check_hardcoding.py
```

The regression tests in `tests/test_cpu_references.py` substitute scripted replies for the local HTTP stream. They reproduce the old failure shapes, exercise rejection of a misleading change, then test an upstream hypothesis. One test enumerates every response permitted across the menus of this ten-turn script and checks the resulting controller arguments. Other tests cover malformed responses, unselected IDs, injected text and the unchanged error limit.

`tests/test_cpu_variants.py` generates 54 bundles. It varies component names, evidence identifiers, control limits and chronology. It also introduces an instruction in a source observation to test quarantine. The planner replies are scripted. These checks exercise the evidence rules without measuring a live model.

The tests in `tests/test_cpu_runner.py` include 90 scripted walks through the clock example, varying read order, test preference and seed. The scripted decisions deliberately exercise reachable actions. They do not measure Qwen accuracy, timing or repeatability. Expected example identifiers belong in tests only. No answer file, prior trace or incident-specific rule is loaded by the live runner.

For a live evaluation, use the same runner on held-out bundles with distinct output directories. Keep unsuccessful runs and compare the initiating component, mechanism, false attributions, abstentions, latency and token cost. Distinguish those measurements from the included deterministic evaluations and offline replays.
