# INC-5eb2ce29: SEV2
**What broke:** duration_s alert on fleet_publish (first affected: fleet_transform)
**Why:** Likely trigger: config bq_reservation.slot_capacity 500 -&gt; 50 on fleet_transform preceded and is linked to: anomalous duration_s, error log, failed run, failed task on fleet_transform
**What to change (NOT APPLIED):**
~~~text
Restore only fleet_transform / bq_reservation.slot_capacity from "50" to "500" in a proposed configuration revision. Confirm the active value still matches "50" and the prior value is compatible.
~~~
**Confidence:** 0.90 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: slot; change and errors fit the same failure class; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A config change preceded the first symptom on fleet_transform at 2026-11-11T04:00:00Z: bq_reservation.slot_capacity (timing only, not proven causal) (L0028)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- fleet_transform first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include anomalous duration_s, error log, failed run, failed task (L0003, L0006, L0024, L0018, L0019)
- downstream fleet_publish showed symptoms afterwards (L0004, L0007, L0025)
- alert received: duration_s alert on fleet_publish (L0001)
- Likely trigger: config bq_reservation.slot_capacity 500 -&gt; 50 on fleet_transform preceded and is linked to: anomalous duration_s, error log, failed run, failed task on fleet_transform (L0028, L0024)

## Missing evidence

## Impact and plan
- Failure domain: gcp_service
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: fleet_publish
- Observed downstream: fleet_publish
- Targets: fleet_transform / bq_reservation.slot_capacity
- Remedy evidence: L0028, L0024
- Prerequisites: Verify the cited version against current state and capture a restore point. Stop on drift.
- Scope: Review scope: fleet_transform, fleet_publish. Observed downstream symptoms: fleet_publish. Other dependencies are potential exposure only.
- Risk: A capacity or routing change can increase cost or move load to another constrained region. A reversal can break consumers that depend on the newer behavior.
- Validate: Reproduce the failure in isolation. Check service health and latency after the change. Compare the same failed input and a passing control before and after the proposed edit. Check fleet_transform, fleet_publish for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression. Check regional service health, quota history and latency against an unaffected region. Escalate to the service owner if degradation persists.
- Rollback: If validation fails, discard the revision. If separately released and symptoms worsen, restore the captured pre-change snapshot (fleet_transform / bq_reservation.slot_capacity at "50") and isolate affected output.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "fleet_publish", "data": {"name": "duration_s_alert", "summary": "duration_s alert on fleet_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "fleet_transform", "data": {"criticality": "medium", "inputs": ["stg.fleet"], "outputs": ["core.fleet"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "fleet_publish", "data": {"criticality": "high", "inputs": ["core.fleet"], "outputs": ["mart.fleet"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "fleet_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "fleet_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "fleet_transform", "data": {"name": "duration_s", "value": 2400}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "fleet_transform", "data": {"name": "duration_s", "value": 2400}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "fleet_transform", "data": {"message": "Slot contention: query queued, resources exhausted", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "fleet_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0028 (config)</summary>

```json
{"component": "fleet_transform", "data": {"actor": "[REDACTED]", "key": "slot_capacity", "new": "50", "old": "500", "resource": "bq_reservation"}, "source": "config", "ts": "2026-11-11T04:00:00Z"}
```
</details>
