# INC-ca73f610: SEV1
**What broke:** row_count alert on sensor_publish (first affected: sensor_ingest)
**Why:** Proximate cause only: sensor_ingest failed with: Zero rows loaded: empty file received from source (the underlying trigger is not established)
**What to change (NOT APPLIED):**
~~~text
Hold changes. Compare the failing input with a known-good batch for counts, units, key uniqueness and required fields. Ask the producer to explain any difference.
~~~
**Confidence:** 0.60 (heuristic, not calibrated). the error states a cause; no linked change found
**Diagnosis status:** proximate_only
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- sensor_ingest first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include anomalous row_count, error log, failed run, failed task (L0002, L0005, L0024, L0018, L0019)
- downstream sensor_publish showed symptoms afterwards (L0004, L0007, L0025)
- downstream sensor_transform showed symptoms afterwards (L0003, L0006, L0026)
- alert received: row_count alert on sensor_publish (L0001)
- Proximate cause only: sensor_ingest failed with: Zero rows loaded: empty file received from source (the underlying trigger is not established) (L0024)

## Missing evidence
- what triggered the error: no linked change was found

## Impact and plan
- Failure domain: data_quality
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: sensor_publish, sensor_transform
- Observed downstream: sensor_publish, sensor_transform
- Targets: none
- Remedy evidence: L0024
- Prerequisites: Compare the failing input with a known-good batch for counts, units, key uniqueness and required fields. Ask the producer to explain any difference. what triggered the error: no linked change was found
- Scope: Review scope: sensor_ingest, sensor_transform, sensor_publish. Observed downstream symptoms: sensor_publish, sensor_transform. Other dependencies are potential exposure only.
- Risk: Reprocessing can duplicate records or change the meaning of historical values. Acting before attribution may obscure the cause.
- Validate: Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.
- Rollback: No change proposed. Preserve the current baseline and evidence for comparison.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "sensor_publish", "data": {"name": "row_count_alert", "summary": "row_count alert on sensor_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "sensor_ingest", "data": {"criticality": "medium", "inputs": ["raw.sensor_src"], "outputs": ["stg.sensor"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "sensor_transform", "data": {"criticality": "medium", "inputs": ["stg.sensor"], "outputs": ["core.sensor"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "sensor_publish", "data": {"criticality": "high", "inputs": ["core.sensor"], "outputs": ["mart.sensor"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0005 (orchestrator)</summary>

```json
{"component": "sensor_ingest", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "sensor_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "sensor_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "sensor_ingest", "data": {"name": "row_count", "value": 0}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "sensor_ingest", "data": {"name": "row_count", "value": 0}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "sensor_ingest", "data": {"message": "Zero rows loaded: empty file received from source", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "sensor_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0026 (logs)</summary>

```json
{"component": "sensor_transform", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
