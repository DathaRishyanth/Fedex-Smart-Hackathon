# INC-24193290: SEV2
**What broke:** error_count alert on search_publish (first affected: search_transform)
**Why:** Possible trigger: config job_spec.memory 8Gi -&gt; 1Gi on search_transform preceded and is linked to: anomalous error_count, error log, failed run, failed task on search_transform
**What to change (NOT APPLIED):**
~~~text
Hold changes. Compare effective runtime settings with the approved deployment manifest and a healthy instance. Check for drift.
~~~
**Confidence:** 0.60 (heuristic, not calibrated). precedes first symptom; change and errors fit the same failure class; only change in scope
**Diagnosis status:** possible_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A config change preceded the first symptom on search_transform at 2026-11-11T04:00:00Z: job_spec.memory (timing only, not proven causal) (L0028)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- search_transform first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include anomalous error_count, error log, failed run, failed task (L0003, L0006, L0024, L0018, L0019)
- downstream search_publish showed symptoms afterwards (L0004, L0007, L0025)
- alert received: error_count alert on search_publish (L0001)
- Possible trigger: config job_spec.memory 8Gi -&gt; 1Gi on search_transform preceded and is linked to: anomalous error_count, error log, failed run, failed task on search_transform (L0028, L0024)

## Missing evidence
- direct mechanism linking the change to the failure; class and timing alone are not enough

## Impact and plan
- Failure domain: infra_config
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: search_publish
- Observed downstream: search_publish
- Targets: none
- Remedy evidence: L0028, L0024
- Prerequisites: Compare effective runtime settings with the approved deployment manifest and a healthy instance. Check for drift. direct mechanism linking the change to the failure; class and timing alone are not enough
- Scope: Review scope: search_transform, search_publish. Observed downstream symptoms: search_publish. Other dependencies are potential exposure only.
- Risk: A stale setting can reintroduce an earlier fault or break other workloads. Acting before attribution may obscure the cause.
- Validate: Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.
- Rollback: No change proposed. Preserve the current baseline and evidence for comparison.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "search_publish", "data": {"name": "error_count_alert", "summary": "error_count alert on search_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "search_transform", "data": {"criticality": "medium", "inputs": ["stg.search"], "outputs": ["core.search"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "search_publish", "data": {"criticality": "high", "inputs": ["core.search"], "outputs": ["mart.search"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "search_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "search_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "search_transform", "data": {"name": "error_count", "value": 6}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "search_transform", "data": {"name": "error_count", "value": 6}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "search_transform", "data": {"message": "OOMKilled: container exceeded resource limit", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "search_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0028 (config)</summary>

```json
{"component": "search_transform", "data": {"actor": "[REDACTED]", "key": "memory", "new": "1Gi", "old": "8Gi", "resource": "job_spec"}, "source": "config", "ts": "2026-11-11T04:00:00Z"}
```
</details>
