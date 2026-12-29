# Incident format and output files

Use the integrated version 1 directory format. Its manifest names approved JSONL exports. Every row has a nonempty component and an ISO 8601 UTC timestamp ending in Z. See [the example](../examples/clock/manifest.json).

| Source | Main fields |
|---|---|
| alerts | name, summary |
| runs | status, inputs and outputs arrays, criticality, sla_deadline |
| orchestrator | state, detail |
| logs | severity, message |
| metrics | name, finite numeric value and at least five baseline samples |
| git | commit, message, diff, optional repository and paths |
| config | resource, key, old, new, actor |
| source_data | Authorized statistics, measured conditions or validation observations |
| history | Prior context, excluded as direct proof |

For normalized constraints include `constraint_id`, `unit`, numeric `old` and `new`, and `bound` of min or max in a config record. Provide the same constraint ID and unit plus numeric `actual` in an abnormal observation. The planner quotes the new and actual values. The verifier checks the counterfactual against the old limit. This optional extension does not require shared error vocabulary.

Bundle files are bounded to 32 MB and 100,000 rows each. Use authorized exports and prefilter large data. Do not supply symlinks, arbitrary database schemas or labels. A separate operator may export immutable Git evidence from a trusted clone. Use full SHAs and a new destination outside the clone.

```bash
python -m agent.git_export --repo /trusted/clone --base FULL_BASE_SHA --head FULL_HEAD_SHA --component transform --ts 2026-01-01T00:00:00Z --path pipeline.sql --out /approved/bundle/git.jsonl
```

Use a separate report directory per run. Inspect `package.json`, `report.html`, `package.md`, `hypotheses.json`, `ledger.json`, `trace.json` and `audit.jsonl`. The package labels model interpretation separately. The approval state is always pending and no agent function can execute a remedy. The dashboard and exported files support review. The engineer can export a separate receipt from the report, then verify it with python -m agent.review. The decision never enters the agent.

