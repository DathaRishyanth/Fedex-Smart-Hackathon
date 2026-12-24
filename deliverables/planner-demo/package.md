# demo-fold: SEV2
**What broke:** Departure totals stopped advancing (first affected: slot_assigner)
**Why:** Likely trigger: config on clock_ingress at 2026-11-01T01:15:00Z “compact_local” preceded “Two UTC instants map to 01:30 without fold_marker” on slot_assigner. Intermediate observation “compact_local emits repeated local times with no fold_marker”.
**What to change (NOT APPLIED):**
~~~text
Review the evidence and request further investigation if necessary. No change proposed at Level 01.
~~~
**Confidence:** 0.75 (heuristic, not calibrated). Precedence and linked observations across 4 sources. Shared identifiers include compact_local, fold_marker. Checks include healthy baseline
**Diagnosis status:** likely_trigger
**Decision:** pending human approval

## Planner interpretation for review
Switching the upstream encoder to compact_local removed the marker that distinguishes two occurrences of 01:30. The assignment stage could no longer tell them apart.
The consumer succeeded before the switch. The later producer sample shows two instants collapsing into one local time. The consumer error describes that same ambiguity.
Evidence L0011, L0012, L0008, L0003
Mode replay

## Chain of evidence
- Run inputs and outputs connect clock_ingress upstream of slot_assigner. (L0002, L0003, L0004, L0005)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has passed its recorded SLA deadline (L0003, L0005, L0006)
- slot_assigner first showed failed run at 2026-11-01T12:00:00Z. Observed symptoms include error log, failed run (L0005, L0008)
- downstream departures showed symptoms afterwards (L0006, L0009)
- alert received: Departure totals stopped advancing (L0001)
- Likely trigger: config on clock_ingress at 2026-11-01T01:15:00Z “compact_local” preceded “Two UTC instants map to 01:30 without fold_marker” on slot_assigner. Intermediate observation “compact_local emits repeated local times with no fold_marker”. (L0011, L0012, L0008, L0003)

## Missing evidence

## Impact and plan
- Failure domain: infra_config
- Severity: a high-criticality job is in the blast radius; a failed job has passed its recorded SLA deadline
- Potential downstream: departures
- Observed downstream: departures
- Targets: none
- Risk: A plausible correlation can still be coincidental. Verify before changing any system.
- Validate: Reproduce the symptom before and after any change.
- Rollback: Revert whatever change is made.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "departures", "data": {"summary": "Departure totals stopped advancing"}, "source": "alerts", "ts": "2026-11-01T12:10:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "clock_ingress", "data": {"inputs": ["raw.times"], "outputs": ["local.times"], "status": "success"}, "source": "runs", "ts": "2026-10-31T23:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "slot_assigner", "data": {"inputs": ["local.times"], "outputs": ["buckets"], "status": "success"}, "source": "runs", "ts": "2026-10-31T23:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "clock_ingress", "data": {"inputs": ["raw.times"], "outputs": ["local.times"], "status": "success"}, "source": "runs", "ts": "2026-11-01T11:58:00Z"}
```
</details>
<details><summary>L0005 (runs)</summary>

```json
{"component": "slot_assigner", "data": {"criticality": "high", "inputs": ["local.times"], "outputs": ["buckets"], "sla_deadline": "2026-11-01T12:04:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-01T12:00:00Z"}
```
</details>
<details><summary>L0006 (runs)</summary>

```json
{"component": "departures", "data": {"inputs": ["buckets"], "outputs": ["totals"], "status": "failed"}, "source": "runs", "ts": "2026-11-01T12:05:00Z"}
```
</details>
<details><summary>L0008 (logs)</summary>

```json
{"component": "slot_assigner", "data": {"message": "Two UTC instants map to 01:30 without fold_marker", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-01T12:00:02Z"}
```
</details>
<details><summary>L0009 (logs)</summary>

```json
{"component": "departures", "data": {"message": "Prior stage produced no buckets", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-01T12:05:02Z"}
```
</details>
<details><summary>L0011 (config)</summary>

```json
{"component": "clock_ingress", "data": {"actor": "[REDACTED]", "key": "walltime_mode", "new": "compact_local", "old": "offset_aware", "resource": "encoder"}, "source": "config", "ts": "2026-11-01T01:15:00Z"}
```
</details>
<details><summary>L0012 (source_data)</summary>

```json
{"component": "clock_ingress", "data": {"distinct_instants": 2, "distinct_local_times": 1, "observation": "compact_local emits repeated local times with no fold_marker"}, "source": "source_data", "ts": "2026-11-01T02:10:00Z"}
```
</details>
