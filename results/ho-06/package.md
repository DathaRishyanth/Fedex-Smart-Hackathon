# INC-bcef11b6: SEV2
**What broke:** alert on promo_serve (first affected: promo_model)
**Why:** not confirmed
**What to change (NOT APPLIED):**
~~~text
Hold changes. Compare join keys, nulls and per-key cardinality on the same input in the previous and current queries.
~~~
**Confidence:** 0.40 (heuristic, not calibrated). competing explanations are too close to separate
**Diagnosis status:** inconclusive
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A git change preceded the first symptom on promo_model at 2026-11-11T03:00:00Z: round price field (timing only, not proven causal) (L0009)
- A git change preceded the first symptom on promo_model at 2026-11-11T04:00:00Z: cast price field (timing only, not proven causal) (L0010)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- promo_model first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include error log, failed run (L0003, L0008)
- downstream promo_serve showed symptoms afterwards (L0004)
- alert received: alert on promo_serve (L0001)

## Missing evidence
- evidence that separates: Likely trigger: commit 'cast price field' on promo_model preceded and is linked to: error log, failed run on promo_model | Likely trigger: commit 'round price field' on promo_model preceded and is linked to: error log, failed run on promo_model

## Impact and plan
- Failure domain: sql_transform
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: promo_serve
- Observed downstream: promo_serve
- Targets: none
- Remedy evidence: L0001, L0003, L0004, L0008, L0009, L0010
- Prerequisites: Compare join keys, nulls and per-key cardinality on the same input in the previous and current queries. evidence that separates: Likely trigger: commit 'cast price field' on promo_model preceded and is linked to: error log, failed run on promo_model | Likely trigger: commit 'round price field' on promo_model preceded and is linked to: error log, failed run on promo_model
- Scope: Review scope: promo_model, promo_serve. Observed downstream symptoms: promo_serve. Other dependencies are potential exposure only.
- Risk: A correction may leave stale or duplicated rows in prior partitions. Acting before attribution may obscure the cause.
- Validate: Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.
- Rollback: No change proposed. Preserve the current baseline and evidence for comparison.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "promo_serve", "data": {"name": "job_alert", "summary": "alert on promo_serve"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "promo_model", "data": {"criticality": "medium", "inputs": ["tmp.promo"], "outputs": ["dw.promo"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "promo_serve", "data": {"criticality": "high", "inputs": ["dw.promo"], "outputs": ["rpt.promo"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0008 (logs)</summary>

```json
{"component": "promo_model", "data": {"message": "query failed on price field", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0009 (git)</summary>

```json
{"component": "promo_model", "data": {"commit": "0263796cda", "diff": "+ ROUND(price)", "message": "round price field"}, "source": "git", "ts": "2026-11-11T03:00:00Z"}
```
</details>
<details><summary>L0010 (git)</summary>

```json
{"component": "promo_model", "data": {"commit": "1d5d29b1e0", "diff": "+ CAST(price AS INT64)", "message": "cast price field"}, "source": "git", "ts": "2026-11-11T04:00:00Z"}
```
</details>
