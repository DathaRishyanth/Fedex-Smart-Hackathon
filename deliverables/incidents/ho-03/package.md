# INC-6327245c: SEV1
**What broke:** alert on quote_serve (first affected: quote_load)
**Why:** Proximate cause only: quote_load failed with: connection refused by source host (the underlying trigger is not established)
**What to change (NOT APPLIED):**
~~~text
For the proximate cause only: Restore the least-privilege grant, credential or network rule.
~~~
**Confidence:** 0.60 (heuristic, not calibrated). the error states a cause; no linked change found
**Diagnosis status:** proximate_only
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- quote_load first showed error log at 2026-11-11T05:00:00Z. Observed symptoms include error log, failed run (L0008, L0002)
- downstream quote_model showed symptoms afterwards (L0003)
- downstream quote_serve showed symptoms afterwards (L0004)
- alert received: alert on quote_serve (L0001)
- Proximate cause only: quote_load failed with: connection refused by source host (the underlying trigger is not established) (L0008)

## Missing evidence
- what triggered the error: no linked change was found

## Impact and plan
- Failure domain: auth_connectivity
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: quote_model, quote_serve
- Observed downstream: quote_model, quote_serve
- Targets: none
- Risk: Over-granting widens access.
- Validate: Test the call with the same identity in staging.
- Rollback: Remove the added grant or rule.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "quote_serve", "data": {"name": "job_alert", "summary": "alert on quote_serve"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "quote_load", "data": {"criticality": "medium", "inputs": ["src.quote"], "outputs": ["tmp.quote"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "quote_model", "data": {"criticality": "medium", "inputs": ["tmp.quote"], "outputs": ["dw.quote"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "quote_serve", "data": {"criticality": "high", "inputs": ["dw.quote"], "outputs": ["rpt.quote"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0008 (logs)</summary>

```json
{"component": "quote_load", "data": {"message": "connection refused by source host", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T05:00:00Z"}
```
</details>
