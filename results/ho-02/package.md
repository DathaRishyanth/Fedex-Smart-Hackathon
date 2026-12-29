# INC-5eff322a: SEV2
**What broke:** alert on meter_serve (first affected: meter_model)
**Why:** Likely trigger: commit 'store distance_km in metres' on meter_load preceded and is linked to: error log, failed run on meter_model
**What to change (NOT APPLIED):**
~~~text
Restore only the implicated behavior in meter_load / commit d4b12f6766. Preserve unrelated edits and compare with the last passing revision.
Prior fragment for comparison only: km
~~~
**Confidence:** 0.75 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: distance, distance_km; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A git change preceded the first symptom on meter_load at 2026-11-11T03:00:00Z: store distance_km in metres (timing only, not proven causal) (L0009)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- meter_model first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include error log, failed run (L0003, L0008)
- downstream meter_serve showed symptoms afterwards (L0004)
- alert received: alert on meter_serve (L0001)
- Likely trigger: commit 'store distance_km in metres' on meter_load preceded and is linked to: error log, failed run on meter_model (L0009, L0008)

## Missing evidence

## Impact and plan
- Failure domain: data_quality
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: meter_serve
- Observed downstream: meter_serve
- Targets: meter_load / commit d4b12f6766
- Remedy evidence: L0009, L0008
- Prerequisites: Verify the cited version against current state and capture a restore point. Stop on drift. Resolve the cited revision to its repository and affected path before editing. No path was supplied.
- Scope: Review scope: meter_load, meter_model, meter_serve. Observed downstream symptoms: meter_serve. Other dependencies are potential exposure only.
- Risk: Reprocessing can duplicate records or change the meaning of historical values. A reversal can break consumers that depend on the newer behavior.
- Validate: Reproduce the failure in isolation. Run the check against past good and bad batches. Compare the same failed input and a passing control before and after the proposed edit. Check meter_load, meter_model, meter_serve for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression. Compare the failing input with a known-good batch for counts, units, key uniqueness and required fields. Ask the producer to explain any difference.
- Rollback: Discard the candidate if tests regress. For a separately released change, restore the saved pre-fix build and reconcile any outputs produced since that release.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "meter_serve", "data": {"name": "job_alert", "summary": "alert on meter_serve"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "meter_model", "data": {"criticality": "medium", "inputs": ["tmp.meter"], "outputs": ["dw.meter"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "meter_serve", "data": {"criticality": "high", "inputs": ["dw.meter"], "outputs": ["rpt.meter"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0008 (logs)</summary>

```json
{"component": "meter_model", "data": {"message": "value out of range in distance_km", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0009 (git)</summary>

```json
{"component": "meter_load", "data": {"commit": "d4b12f6766", "diff": "- km\n+ km*1000 AS distance_km", "message": "store distance_km in metres"}, "source": "git", "ts": "2026-11-11T03:00:00Z"}
```
</details>
