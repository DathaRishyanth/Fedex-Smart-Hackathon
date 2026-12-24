# INC-b81f37a0: SEV2
**What broke:** alert on audit_serve (first affected: audit_model)
**Why:** not confirmed
**What to change (NOT APPLIED):**
~~~text
Collect the missing evidence before changing anything. Provisional until the cause is confirmed: Have the component owner review the listed evidence before any change.
~~~
**Confidence:** 0.00 (heuristic, not calibrated). no testable hypothesis
**Diagnosis status:** inconclusive
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- audit_model first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include anomalous row_count, error log, failed run (L0003, L0020, L0015, L0016)
- downstream audit_serve showed symptoms afterwards (L0004)
- alert received: alert on audit_serve (L0001)

## Missing evidence
- a code or config change, or an error that states a cause

## Impact and plan
- Failure domain: generic
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: audit_serve
- Observed downstream: audit_serve
- Targets: none
- Risk: Cause is unclassified; acting on a guess may make things worse.
- Validate: Reproduce the symptom before and after any change.
- Rollback: Revert whatever change is made.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "audit_serve", "data": {"name": "job_alert", "summary": "alert on audit_serve"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "audit_model", "data": {"criticality": "medium", "inputs": ["tmp.audit"], "outputs": ["dw.audit"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "audit_serve", "data": {"criticality": "high", "inputs": ["dw.audit"], "outputs": ["rpt.audit"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0015 (metrics)</summary>

```json
{"component": "audit_model", "data": {"name": "row_count", "value": 100}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0016 (metrics)</summary>

```json
{"component": "audit_model", "data": {"name": "row_count", "value": 100}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0020 (logs)</summary>

```json
{"component": "audit_model", "data": {"message": "step ended abnormally", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
