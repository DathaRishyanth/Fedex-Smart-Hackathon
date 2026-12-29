# demo-fold: SEV2
**What broke:** Departure totals stopped advancing (first affected: slot_assigner)
**Why:** Likely trigger: config on clock_ingress at 2026-11-01T01:15:00Z “compact_local” preceded “Two UTC instants map to 01:30 without fold_marker” on slot_assigner. Intermediate observation “compact_local emits repeated local times with no fold_marker”.
**What to change (NOT APPLIED):**
~~~text
Restore only clock_ingress / encoder.walltime_mode from "compact_local" to "offset_aware" in a proposed configuration revision. Confirm the active value still matches "compact_local" and the prior value is compatible.
~~~
**Confidence:** 0.75 (heuristic, not calibrated). Precedence and linked observations across 4 sources. Shared identifiers include compact_local, fold_marker. Checks include healthy baseline
**Diagnosis status:** likely_trigger
**Decision:** pending human approval

## Planner interpretation for review
The configuration change may have changed how a value was interpreted, leading to the observed logged condition through the input observation. Shared terms include compact_local, fold_marker.
The cited independent observation supports the proposed mechanism.
Evidence L0012, L0011, L0008, L0003
Mode replay

## Chain of evidence
- Run inputs and outputs connect clock_ingress upstream of slot_assigner. (L0002, L0003, L0004, L0005)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has passed its recorded SLA deadline (L0003, L0005, L0006)
- slot_assigner first showed failed run at 2026-11-01T12:00:00Z. Observed symptoms include error log, failed run (L0005, L0008)
- downstream departures showed symptoms afterwards (L0006, L0009)
- alert received: Departure totals stopped advancing (L0001)
- Likely trigger: config on clock_ingress at 2026-11-01T01:15:00Z “compact_local” preceded “Two UTC instants map to 01:30 without fold_marker” on slot_assigner. Intermediate observation “compact_local emits repeated local times with no fold_marker”. (L0012, L0011, L0008, L0003)

## Missing evidence

## Impact and plan
- Failure domain: data_quality
- Severity: a high-criticality job is in the blast radius; a failed job has passed its recorded SLA deadline
- Potential downstream: departures
- Observed downstream: departures
- Targets: clock_ingress / encoder.walltime_mode
- Remedy evidence: L0012, L0011, L0008, L0003
- Prerequisites: Verify the cited version against current state and capture a restore point. Stop on drift.
- Scope: Review scope: clock_ingress, slot_assigner, departures. Observed downstream symptoms: departures. Other dependencies are potential exposure only.
- Risk: Reprocessing can duplicate records or change the meaning of historical values. A reversal can break consumers that depend on the newer behavior.
- Validate: Reproduce the failure in isolation. Run the check against past good and bad batches. Compare the same failed input and a passing control before and after the proposed edit. Check clock_ingress, slot_assigner, departures for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression. Compare the failing input with a known-good batch for counts, units, key uniqueness and required fields. Ask the producer to explain any difference.
- Rollback: If validation fails, discard the revision. If separately released and symptoms worsen, restore the captured pre-change snapshot (clock_ingress / encoder.walltime_mode at "compact_local") and isolate affected output.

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
<details><summary>L0011 (source_data)</summary>

```json
{"component": "clock_ingress", "data": {"distinct_instants": 2, "distinct_local_times": 1, "observation": "compact_local emits repeated local times with no fold_marker"}, "source": "source_data", "ts": "2026-11-01T02:10:00Z"}
```
</details>
<details><summary>L0012 (config)</summary>

```json
{"component": "clock_ingress", "data": {"actor": "[REDACTED]", "key": "walltime_mode", "new": "compact_local", "old": "offset_aware", "resource": "encoder"}, "source": "config", "ts": "2026-11-01T01:15:00Z"}
```
</details>
