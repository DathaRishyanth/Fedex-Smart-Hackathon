# INC-08c4242b: SEV2
**What broke:** alert on stock_serve (first affected: stock_model)
**Why:** Likely trigger: config job_params.batch_rows 1000 -&gt; 1000000 on stock_model preceded and is linked to: error log, failed run on stock_model
**What to change (NOT APPLIED):**
~~~text
Restore only stock_model / job_params.batch_rows from "1000000" to "1000" in a proposed configuration revision. Confirm the active value still matches "1000000" and the prior value is compatible.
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
- Targets: stock_model / job_params.batch_rows
- Remedy evidence: L0011, L0010
- Prerequisites: Verify the cited version against current state and capture a restore point. Stop on drift.
- Scope: Review scope: stock_model, stock_serve. Observed downstream symptoms: stock_serve. Other dependencies are potential exposure only.
- Risk: A stale setting can reintroduce an earlier fault or break other workloads. A reversal can break consumers that depend on the newer behavior.
- Validate: Reproduce the failure in isolation. Plan the IaC change and deploy to staging. Compare the same failed input and a passing control before and after the proposed edit. Check stock_model, stock_serve for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression. Compare effective runtime settings with the approved deployment manifest and a healthy instance. Check for drift.
- Rollback: If validation fails, discard the revision. If separately released and symptoms worsen, restore the captured pre-change snapshot (stock_model / job_params.batch_rows at "1000000") and isolate affected output.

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
