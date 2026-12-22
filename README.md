# SignalTrace — Level 01 | FedEx SMART Hackathon

Autonomous, read-only incident detection and root-cause analysis. Given an abnormal signal, SignalTrace investigates connected data services, ranks evidence-backed hypotheses, reports what went wrong, where and why, or explicitly abstains. The demonstration streams synthetic logistics telemetry; no FedEx systems are connected. Level 01 ends at diagnosis. The optional Level 02 draft is not part of the qualifying demo.

## Run in one command

Python 3.10+; no third-party Python dependencies. Git CLI required only for local Git snapshot inspection and its test.

```bash
python -m rca.demo --scenario schema
```

Open http://127.0.0.1:8000. A separate simulator streams data into a fresh temporary SQLite database. Inspect the signal, incident severity, suspected cause, confidence, evidence, blast radius and tool audit. Ctrl+C stops the demo. Other scenarios: `pipeline`, `cloud`, `application`, `warehouse`, `backpressure`, `permission`, `network`, `api_limit`, `quality`, `sql`, `healthy`, `unknown`.

```bash
python -m rca.platform --db telemetry.db --scenario cloud
python -m rca.agent --db telemetry.db --target dashboard
python -m rca.evaluate telemetry.db --out results/cloud
python -m rca.dashboard --db telemetry.db
python -m unittest discover -s tests -v
```

**The simulator resets its own test database: never point it at a real data platform.** The investigator is read-only. The report exporter writes only to a separate, new local output directory.

## Run on a normalized incident bundle

```bash
python -m rca.evaluate examples/schema-bundle.json --out results/schema
python -m rca.dashboard --bundle examples/schema-bundle.json
```

The adapter accepts SQLite tables or a UTF-8 JSON object (max 32 MB) with three collections:

```json
{"metrics":[{"ts":1710000000,"service":"ingest","metric":"lag","value":2.1}],"events":[{"ts":1710000031,"service":"ingest","kind":"log","message":"ERROR consumer disconnected"}],"lineage":[{"parent":"ingest","child":"warehouse"}]}
```

Provide 30 healthy baseline observations and at least two incident observations per relevant metric. Timestamps are integer Unix seconds. Keep service names consistent across sources. Event types: `alert`, `log`, `run`, `config`, `deploy`, `capacity`, `cloud`, `source`, `history`, `code`, `sla`, `impact`, `change`. Normalize authorized logs, pipeline run history, configurations, cloud health, source statistics, incidents and code snapshots into this format. The adapter does not yet parse arbitrary vendor formats. Use `--target SERVICE` for a specified symptom. The agent reports grouped anomalies and diagnoses one selected group at a time; repeat with another target when appropriate.

For a trusted local Git clone, inspect committed blobs at an immutable full revision SHA without checking out or writing:

```bash
python -m rca.agent --bundle examples/schema-bundle.json --git-repo /path/to/clone --git-revision FULL_COMMIT_SHA --git-path pipeline.py --git-service transform
```

File paths are explicitly configured by an operator, not accepted from logs. The agent retrieves code as evidence; semantic code-diff analysis is limited. Use read-only filesystem permissions in an actual environment.

## Workflow

```mermaid
flowchart LR
  A[Live SQLite or JSON incident bundle] --> B[Observe and detect]
  B --> C[Group alerts and trace lineage]
  C --> D[Domain-specific playbook]
  D --> E[Retrieve contextual evidence]
  E --> F[Rank and verify hypotheses]
  F -->|Thin evidence: wider bounded reads| D
  F --> G[Grounded RCA or abstention]
  G --> H[Dashboard, JSON, HTML and trace]
```

- Detection: median/MAD robust baseline (first 30 samples), two same-direction deviations exceeding six robust scales. A single spike is not a persistent anomaly. Group by time and graph reachability. Name first observed affected component; distinguish from suspected cause.
- Investigation: inspect upstream and downstream dependencies; retrieve logs, execution history, configuration, changes, source statistics, code and past incidents through typed playbooks. Generic fallback widens the evidence window when corroboration is missing. Record each loop. The ranking considers even upstream components without metrics as lower-confidence hypotheses.
- Diagnosis: score local anomaly, onset precedence, downstream correlation, corroborating error and earlier change. Penalize close competitors; confidence >= .80 plus corroboration required. Confidence is an uncalibrated heuristic, not a probability. Root cause evidence, claim IDs, a timeline and retrieved graph edges support the diagnosis. Unknown cases list missing evidence rather than guessing.
- Severity: observed affected components plus reported SLA and business impact; report observed and potential blast radius separately. Business impact is reported, not inferred as a measured financial cost.
- Results: `report.json`, `report.html` with expandable evidence and trace, `trace.json` with tool calls, parameters, counts, previews, hypothesis decisions, reinvestigation loops and usage. Level 01 CLI/UI stops at RCA. `--level2-draft` is optional advisory text only, never execution.

### Failure classes and extensibility

All nine specified categories have synthetic test fixtures: pipeline, schema/data contract, SQL, GCP service, identity/connectivity, infrastructure, API/dependency, source quality, application code. `PLAYBOOKS` in `rca/investigation.py` maps generic failure classes to evidence types. `domain()` in `rca/agent.py` routes using generic vocabulary; it does not look up incident IDs or known answers. Add a new class by adding a playbook and routing vocabulary, and test different symptoms and sources. Unknown patterns use `unclassified`. The investigator never reads simulator labels. This is a heuristic statistical/agentic framework, not a trained semantic classifier.

## Guardrails and reproducibility

SQLite uses `mode=ro`, `query_only`, a restrictive authorizer, fixed parameterized queries, snapshots and a query deadline. Denied SQL operations audited. JSON is read-only; local Git uses bounded committed-object reads. The loopback dashboard is GET-only, and HTML escapes untrusted text. No tools for restart, deployment, writes, permission changes or remediation. Recognizable instruction-like data is flagged, never followed. Best-effort secret/PII redaction is not a full DLP guarantee.

Default workflow runs locally with no LLM/API key. Optional `--llm` requests OpenAI Chat Completions using anonymous component indices, numeric anomaly values/timing and coarse status/domain labels, not raw logs, code, identifiers or credentials. Model selects at most two allowed follow-up reads; deterministic ranking controls diagnosis. Generated summary is unverified. Only enable in an approved environment; external API has been mocked, not live-tested. Model/version, prompts, parameters, token/tool-call counts, elapsed time and seed policy appear in usage. See `USAGE.md`.

## Verification

17 automated test methods passed, including 70 known synthetic fault runs, 10 healthy and 10 insufficient-evidence runs. Additional checks: renamed topology, JSON/SQLite parity, alert grouping, evidence references, Git read-only inspection, varied sampling cadence, denied writes, redaction/injection, streaming and mocked LLM planning. These are controlled synthetic tests, not production or judge-hidden accuracy. `examples/schema-output/` contains the actual exported demonstration report/HTML/trace. `DESIGN.md`, `Design_Document.pdf`, `USAGE.md` and `SignalTrace_Level01.pptx` accompany the source.

## Remaining environment dependencies and limitations

Actual practice bundles, exact export schemas, GCP project/log access, approved model credentials and judge environment were not supplied. The agent currently assumes healthy baseline, bounded history, mostly single-fault evidence and normalized exports. It ranks correlation, not proven causality. Simultaneous incidents on the same metric, production connectors, semantic code-diff reasoning, full PII protection, calibrated confidence and external model integration need further validation. The PDF requires teams to build during the hackathon. Confirm permitted timing and AI assistance, accurately complete attribution, and do not misrepresent unaided authorship.
