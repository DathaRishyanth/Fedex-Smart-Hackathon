# INC-788eb2ef: SEV2
**What broke:** error_count alert on ads_publish (first affected: ads_transform)
**Why:** Possible trigger: commit 'add ratio to select' on ads_transform preceded and is linked to: anomalous error_count, error log, failed run, failed task on ads_transform
**What to change (NOT APPLIED):**
~~~text
Hold changes. Compare join keys, nulls and per-key cardinality on the same input in the previous and current queries.
~~~
**Confidence:** 0.60 (heuristic, not calibrated). precedes first symptom; change and errors fit the same failure class; only change in scope
**Diagnosis status:** possible_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A git change preceded the first symptom on ads_transform at 2026-11-11T04:00:00Z: add ratio to select (timing only, not proven causal) (L0027)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- ads_transform first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include anomalous error_count, error log, failed run, failed task (L0003, L0006, L0024, L0018, L0019)
- downstream ads_publish showed symptoms afterwards (L0004, L0007, L0025)
- alert received: error_count alert on ads_publish (L0001)
- Possible trigger: commit 'add ratio to select' on ads_transform preceded and is linked to: anomalous error_count, error log, failed run, failed task on ads_transform (L0027, L0024)

## Missing evidence
- direct mechanism linking the change to the failure; class and timing alone are not enough

## Impact and plan
- Failure domain: sql_transform
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: ads_publish
- Observed downstream: ads_publish
- Targets: none
- Remedy evidence: L0027, L0024
- Prerequisites: Compare join keys, nulls and per-key cardinality on the same input in the previous and current queries. direct mechanism linking the change to the failure; class and timing alone are not enough
- Scope: Review scope: ads_transform, ads_publish. Observed downstream symptoms: ads_publish. Other dependencies are potential exposure only.
- Risk: A correction may leave stale or duplicated rows in prior partitions. Acting before attribution may obscure the cause.
- Validate: Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.
- Rollback: No change proposed. Preserve the current baseline and evidence for comparison.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "ads_publish", "data": {"name": "error_count_alert", "summary": "error_count alert on ads_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "ads_transform", "data": {"criticality": "medium", "inputs": ["stg.ads"], "outputs": ["core.ads"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "ads_publish", "data": {"criticality": "high", "inputs": ["core.ads"], "outputs": ["mart.ads"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "ads_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "ads_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "ads_transform", "data": {"name": "error_count", "value": 9}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "ads_transform", "data": {"name": "error_count", "value": 9}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "ads_transform", "data": {"message": "Query error: division by zero", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "ads_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0027 (git)</summary>

```json
{"component": "ads_transform", "data": {"commit": "6dfebd9fc5", "diff": "+ SELECT clicks/impressions AS ctr", "message": "add ratio to select"}, "source": "git", "ts": "2026-11-11T04:00:00Z"}
```
</details>
