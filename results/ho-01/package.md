# INC-550a49ea: SEV1
**What broke:** alert on parcel_serve (first affected: parcel_load)
**Why:** Likely trigger: commit 'drop column region_code' on parcel_load preceded and is linked to: error log, failed run on parcel_load
**What to change (NOT APPLIED):**
~~~text
Restore only the implicated behavior in parcel_load / commit f30c64e5c1. Preserve unrelated edits and compare with the last passing revision.
Proposed field restoration (illustration only)
+ region_code STRING
~~~
**Confidence:** 0.75 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: code, region, region_code; change and errors fit the same failure class
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A git change preceded the first symptom on parcel_load at 2026-11-11T02:00:00Z: drop column region_code (timing only, not proven causal) (L0009)
- A config change preceded the first symptom on parcel_load at 2026-11-11T05:00:00Z: labels.cost_center (timing only, not proven causal) (L0010)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- parcel_load first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include error log, failed run (L0002, L0008)
- downstream parcel_model showed symptoms afterwards (L0003)
- downstream parcel_serve showed symptoms afterwards (L0004)
- alert received: alert on parcel_serve (L0001)
- Likely trigger: commit 'drop column region_code' on parcel_load preceded and is linked to: error log, failed run on parcel_load (L0009, L0008)

## Missing evidence

## Impact and plan
- Failure domain: schema_contract
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: parcel_model, parcel_serve
- Observed downstream: parcel_model, parcel_serve
- Targets: parcel_load / commit f30c64e5c1
- Remedy evidence: L0009, L0008
- Prerequisites: Verify the cited version against current state and capture a restore point. Stop on drift. Resolve the cited revision to its repository and affected path before editing. No path was supplied.
- Scope: Review scope: parcel_load, parcel_model, parcel_serve. Observed downstream symptoms: parcel_model, parcel_serve. Other dependencies are potential exposure only.
- Risk: A field or type change can silently corrupt existing consumers. A reversal can break consumers that depend on the newer behavior.
- Validate: Reproduce the failure in isolation. Validate the schema against every consumer in lineage. Compare the same failed input and a passing control before and after the proposed edit. Check parcel_load, parcel_model, parcel_serve for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression. Diff the producer schema against every consuming contract and request one failing record with its schema version.
- Rollback: Discard the candidate if tests regress. For a separately released change, restore the saved pre-fix build and reconcile any outputs produced since that release.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "parcel_serve", "data": {"name": "job_alert", "summary": "alert on parcel_serve"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "parcel_load", "data": {"criticality": "medium", "inputs": ["src.parcel"], "outputs": ["tmp.parcel"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "parcel_model", "data": {"criticality": "medium", "inputs": ["tmp.parcel"], "outputs": ["dw.parcel"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "parcel_serve", "data": {"criticality": "high", "inputs": ["dw.parcel"], "outputs": ["rpt.parcel"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0008 (logs)</summary>

```json
{"component": "parcel_load", "data": {"message": "Schema mismatch: missing column region_code", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0009 (git)</summary>

```json
{"component": "parcel_load", "data": {"commit": "f30c64e5c1", "diff": "- region_code STRING", "message": "drop column region_code"}, "source": "git", "ts": "2026-11-11T02:00:00Z"}
```
</details>
<details><summary>L0010 (config)</summary>

```json
{"component": "parcel_load", "data": {"actor": "[REDACTED]", "key": "cost_center", "new": "b", "old": "a", "resource": "labels"}, "source": "config", "ts": "2026-11-11T05:00:00Z"}
```
</details>
