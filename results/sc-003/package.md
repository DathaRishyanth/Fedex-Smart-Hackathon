# INC-0c95c7ec: SEV1
**What broke:** error_count alert on billing_publish (first affected: billing_ingest)
**Why:** Likely trigger: commit 'rename column amount_minor to amount' on billing_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on billing_ingest
**What to change (NOT APPLIED):**
~~~text
Restore only the implicated behavior in billing_ingest / commit acd14c7a6c. Preserve unrelated edits and compare with the last passing revision.
Prior fragment for comparison only: amount_minor INT64
~~~
**Confidence:** 0.90 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: amount, amount_minor, minor; change and errors fit the same failure class; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A git change preceded the first symptom on billing_ingest at 2026-11-11T04:00:00Z: rename column amount_minor to amount (timing only, not proven causal) (L0028)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- billing_ingest first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include anomalous error_count, error log, failed run, failed task (L0002, L0005, L0024, L0018, L0019)
- downstream billing_publish showed symptoms afterwards (L0004, L0007, L0025)
- downstream billing_transform showed symptoms afterwards (L0003, L0006, L0026)
- alert received: error_count alert on billing_publish (L0001)
- Likely trigger: commit 'rename column amount_minor to amount' on billing_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on billing_ingest (L0028, L0024)

## Missing evidence

## Impact and plan
- Failure domain: schema_contract
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: billing_publish, billing_transform
- Observed downstream: billing_publish, billing_transform
- Targets: billing_ingest / commit acd14c7a6c
- Remedy evidence: L0028, L0024
- Prerequisites: Verify the cited version against current state and capture a restore point. Stop on drift. Resolve the cited revision to its repository and affected path before editing. No path was supplied.
- Scope: Review scope: billing_ingest, billing_transform, billing_publish. Observed downstream symptoms: billing_publish, billing_transform. Other dependencies are potential exposure only.
- Risk: A field or type change can silently corrupt existing consumers. A reversal can break consumers that depend on the newer behavior.
- Validate: Reproduce the failure in isolation. Validate the schema against every consumer in lineage. Compare the same failed input and a passing control before and after the proposed edit. Check billing_ingest, billing_transform, billing_publish for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression. Diff the producer schema against every consuming contract and request one failing record with its schema version.
- Rollback: Discard the candidate if tests regress. For a separately released change, restore the saved pre-fix build and reconcile any outputs produced since that release.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "billing_publish", "data": {"name": "error_count_alert", "summary": "error_count alert on billing_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "billing_ingest", "data": {"criticality": "medium", "inputs": ["raw.billing_src"], "outputs": ["stg.billing"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "billing_transform", "data": {"criticality": "medium", "inputs": ["stg.billing"], "outputs": ["core.billing"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "billing_publish", "data": {"criticality": "high", "inputs": ["core.billing"], "outputs": ["mart.billing"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0005 (orchestrator)</summary>

```json
{"component": "billing_ingest", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "billing_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "billing_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "billing_ingest", "data": {"name": "error_count", "value": 40}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "billing_ingest", "data": {"name": "error_count", "value": 40}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "billing_ingest", "data": {"message": "Schema mismatch: no such field amount_minor", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "billing_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0026 (logs)</summary>

```json
{"component": "billing_transform", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0028 (git)</summary>

```json
{"component": "billing_ingest", "data": {"commit": "acd14c7a6c", "diff": "- amount_minor INT64\n+ amount NUMERIC", "message": "rename column amount_minor to amount"}, "source": "git", "ts": "2026-11-11T04:00:00Z"}
```
</details>
