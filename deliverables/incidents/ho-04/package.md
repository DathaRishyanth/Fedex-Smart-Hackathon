# INC-08c4242b: SEV2
**What broke:** alert on stock_serve (first affected: stock_model)
**Why:** Likely trigger: config job_params.batch_rows 1000 -&gt; 1000000 on stock_model preceded and is linked to: error log, failed run on stock_model
**What to change (NOT APPLIED):**
~~~text
Restore job_params.batch_rows on stock_model through IaC.
Proposed change (not applied):
- 1000000
+ 1000
~~~
**Confidence:** 0.90 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: batch; change and errors fit the same failure class; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A config change preceded the first symptom on stock_model at 2026-11-11T04:00:00Z: job_params.batch_rows (timing only, not proven causal) (L0011)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0004, L0005)
- stock_model first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include error log, failed run (L0004, L0010)
- downstream stock_serve showed symptoms afterwards (L0005)
- alert received: alert on stock_serve (L0001)
- Likely trigger: config job_params.batch_rows 1000 -&gt; 1000000 on stock_model preceded and is linked to: error log, failed run on stock_model (L0011, L0010)

## Missing evidence

## Impact and plan
- Failure domain: infra_config
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: stock_serve
- Observed downstream: stock_serve
- Targets: stock_model: job_params.batch_rows
- Risk: Drift if edited outside IaC.
- Validate: In staging, apply the proposal and re-run stock_model, then stock_serve. Plan the IaC change and deploy to staging. Confirm the original symptom is gone.
- Rollback: Set job_params.batch_rows back to 1000000.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "stock_serve", "data": {"name": "job_alert", "summary": "alert on stock_serve"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "stock_model", "data": {"criticality": "medium", "inputs": ["tmp.stock"], "outputs": ["dw.stock"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0005 (runs)</summary>

```json
{"component": "stock_serve", "data": {"criticality": "high", "inputs": ["dw.stock"], "outputs": ["rpt.stock"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0010 (logs)</summary>

```json
{"component": "stock_model", "data": {"message": "memory limit exceeded while buffering batch", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0011 (config)</summary>

```json
{"component": "stock_model", "data": {"actor": "[REDACTED]", "key": "batch_rows", "new": "1000000", "old": "1000", "resource": "job_params"}, "source": "config", "ts": "2026-11-11T04:00:00Z"}
```
</details>
