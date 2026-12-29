# INC-1c168adb: SEV1
**What broke:** duration_s alert on orders_publish (first affected: orders_ingest)
**Why:** Proximate cause only: orders_ingest failed with: Task failed: worker killed after out of memory (the underlying trigger is not established)
**What to change (NOT APPLIED):**
~~~text
Hold changes. Compare the failed task's peak memory, heartbeat gaps and time limit with the last successful run. Check retry idempotency before a replay.
~~~
**Confidence:** 0.60 (heuristic, not calibrated). the error states a cause; no linked change found
**Diagnosis status:** proximate_only
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- orders_ingest first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include anomalous duration_s, error log, failed run, failed task (L0002, L0005, L0024, L0018, L0019)
- downstream orders_publish showed symptoms afterwards (L0004, L0007, L0025)
- downstream orders_transform showed symptoms afterwards (L0003, L0006, L0026)
- alert received: duration_s alert on orders_publish (L0001)
- Proximate cause only: orders_ingest failed with: Task failed: worker killed after out of memory (the underlying trigger is not established) (L0024)

## Missing evidence
- what triggered the error: no linked change was found

## Impact and plan
- Failure domain: pipeline_failure
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: orders_publish, orders_transform
- Observed downstream: orders_publish, orders_transform
- Targets: none
- Remedy evidence: L0024
- Prerequisites: Compare the failed task's peak memory, heartbeat gaps and time limit with the last successful run. Check retry idempotency before a replay. what triggered the error: no linked change was found
- Scope: Review scope: orders_ingest, orders_transform, orders_publish. Observed downstream symptoms: orders_publish, orders_transform. Other dependencies are potential exposure only.
- Risk: A repeated job can duplicate output or miss its delivery window. Acting before attribution may obscure the cause.
- Validate: Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.
- Rollback: No change proposed. Preserve the current baseline and evidence for comparison.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "orders_publish", "data": {"name": "duration_s_alert", "summary": "duration_s alert on orders_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "orders_ingest", "data": {"criticality": "medium", "inputs": ["raw.orders_src"], "outputs": ["stg.orders"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "orders_transform", "data": {"criticality": "medium", "inputs": ["stg.orders"], "outputs": ["core.orders"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "orders_publish", "data": {"criticality": "high", "inputs": ["core.orders"], "outputs": ["mart.orders"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0005 (orchestrator)</summary>

```json
{"component": "orders_ingest", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "orders_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "orders_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "orders_ingest", "data": {"name": "duration_s", "value": 900}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "orders_ingest", "data": {"name": "duration_s", "value": 900}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "orders_ingest", "data": {"message": "Task failed: worker killed after out of memory", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "orders_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0026 (logs)</summary>

```json
{"component": "orders_transform", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
