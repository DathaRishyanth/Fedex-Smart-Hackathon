# INC-72b40fb1: SEV2
**What broke:** duration_s alert on clicks_publish (first affected: clicks_transform)
**Why:** Proximate cause only: clicks_transform failed with: Task timed out after 3600s with no heartbeat (the underlying trigger is not established)
**What to change (NOT APPLIED):**
~~~text
For the proximate cause only: Address the failing task's resource or time limit, then have a human re-run it.
~~~
**Confidence:** 0.60 (heuristic, not calibrated). the error states a cause; no linked change found
**Diagnosis status:** proximate_only
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- clicks_transform first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include anomalous duration_s, error log, failed run, failed task (L0003, L0006, L0024, L0018, L0019)
- downstream clicks_publish showed symptoms afterwards (L0004, L0007, L0025)
- alert received: duration_s alert on clicks_publish (L0001)
- Proximate cause only: clicks_transform failed with: Task timed out after 3600s with no heartbeat (the underlying trigger is not established) (L0024)

## Missing evidence
- what triggered the error: no linked change was found

## Impact and plan
- Failure domain: pipeline_failure
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: clicks_publish
- Observed downstream: clicks_publish
- Targets: none
- Risk: A re-run may duplicate writes if the task is not idempotent.
- Validate: Run in staging and compare row counts.
- Rollback: Restore the previous task settings.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "clicks_publish", "data": {"name": "duration_s_alert", "summary": "duration_s alert on clicks_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "clicks_transform", "data": {"criticality": "medium", "inputs": ["stg.clicks"], "outputs": ["core.clicks"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "clicks_publish", "data": {"criticality": "high", "inputs": ["core.clicks"], "outputs": ["mart.clicks"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "clicks_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "clicks_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "clicks_transform", "data": {"name": "duration_s", "value": 3600}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "clicks_transform", "data": {"name": "duration_s", "value": 3600}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "clicks_transform", "data": {"message": "Task timed out after 3600s with no heartbeat", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "clicks_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
