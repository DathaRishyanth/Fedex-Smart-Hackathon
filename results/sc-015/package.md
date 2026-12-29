# INC-811f2a14: SEV1
**What broke:** null_ratio alert on survey_publish (first affected: survey_ingest)
**Why:** Proximate cause only: survey_ingest failed with: Assertion failed: null ratio above threshold in source file (the underlying trigger is not established)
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
- survey_ingest first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include anomalous null_ratio, error log, failed run, failed task (L0002, L0005, L0024, L0018, L0019)
- downstream survey_publish showed symptoms afterwards (L0004, L0007, L0025)
- downstream survey_transform showed symptoms afterwards (L0003, L0006, L0026)
- alert received: null_ratio alert on survey_publish (L0001)
- Proximate cause only: survey_ingest failed with: Assertion failed: null ratio above threshold in source file (the underlying trigger is not established) (L0024)

## Missing evidence
- what triggered the error: no linked change was found

## Impact and plan
- Failure domain: data_quality
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: survey_publish, survey_transform
- Observed downstream: survey_publish, survey_transform
- Targets: none
- Remedy evidence: L0024
- Prerequisites: Compare the failing input with a known-good batch for counts, units, key uniqueness and required fields. Ask the producer to explain any difference. what triggered the error: no linked change was found
- Scope: Review scope: survey_ingest, survey_transform, survey_publish. Observed downstream symptoms: survey_publish, survey_transform. Other dependencies are potential exposure only.
- Risk: Reprocessing can duplicate records or change the meaning of historical values. Acting before attribution may obscure the cause.
- Validate: Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.
- Rollback: No change proposed. Preserve the current baseline and evidence for comparison.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "survey_publish", "data": {"name": "null_ratio_alert", "summary": "null_ratio alert on survey_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "survey_ingest", "data": {"criticality": "medium", "inputs": ["raw.survey_src"], "outputs": ["stg.survey"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "survey_transform", "data": {"criticality": "medium", "inputs": ["stg.survey"], "outputs": ["core.survey"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "survey_publish", "data": {"criticality": "high", "inputs": ["core.survey"], "outputs": ["mart.survey"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0005 (orchestrator)</summary>

```json
{"component": "survey_ingest", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "survey_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "survey_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "survey_ingest", "data": {"name": "null_ratio", "value": 0.62}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "survey_ingest", "data": {"name": "null_ratio", "value": 0.62}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "survey_ingest", "data": {"message": "Assertion failed: null ratio above threshold in source file", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "survey_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0026 (logs)</summary>

```json
{"component": "survey_transform", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
