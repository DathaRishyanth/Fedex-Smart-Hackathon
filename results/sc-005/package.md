# INC-fe14010b: SEV2
**What broke:** row_count alert on ledger_publish (first affected: ledger_transform)
**Why:** Likely trigger: commit 'simplify join condition' on ledger_transform preceded and is linked to: anomalous row_count, error log, failed run, failed task on ledger_transform
**What to change (NOT APPLIED):**
~~~text
Restore only the implicated behavior in ledger_transform / commit 850bf1071c. Preserve unrelated edits and compare with the last passing revision.
Prior fragment for comparison only: ON a.id=b.id AND a.day=b.day
~~~
**Confidence:** 0.90 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: join; change and errors fit the same failure class; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A git change preceded the first symptom on ledger_transform at 2026-11-11T04:00:00Z: simplify join condition (timing only, not proven causal) (L0027)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- ledger_transform first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include anomalous row_count, error log, failed run, failed task (L0003, L0006, L0024, L0018, L0019)
- downstream ledger_publish showed symptoms afterwards (L0004, L0007, L0025)
- alert received: row_count alert on ledger_publish (L0001)
- Likely trigger: commit 'simplify join condition' on ledger_transform preceded and is linked to: anomalous row_count, error log, failed run, failed task on ledger_transform (L0027, L0024)

## Missing evidence

## Impact and plan
- Failure domain: sql_transform
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: ledger_publish
- Observed downstream: ledger_publish
- Targets: ledger_transform / commit 850bf1071c
- Remedy evidence: L0027, L0024
- Prerequisites: Verify the cited version against current state and capture a restore point. Stop on drift. Resolve the cited revision to its repository and affected path before editing. No path was supplied.
- Scope: Review scope: ledger_transform, ledger_publish. Observed downstream symptoms: ledger_publish. Other dependencies are potential exposure only.
- Risk: A correction may leave stale or duplicated rows in prior partitions. A reversal can break consumers that depend on the newer behavior.
- Validate: Reproduce the failure in isolation. Run the query on a sample and check keys and counts. Compare the same failed input and a passing control before and after the proposed edit. Check ledger_transform, ledger_publish for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression. Compare join keys, nulls and per-key cardinality on the same input in the previous and current queries.
- Rollback: Discard the candidate if tests regress. For a separately released change, restore the saved pre-fix build and reconcile any outputs produced since that release.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "ledger_publish", "data": {"name": "row_count_alert", "summary": "row_count alert on ledger_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "ledger_transform", "data": {"criticality": "medium", "inputs": ["stg.ledger"], "outputs": ["core.ledger"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "ledger_publish", "data": {"criticality": "high", "inputs": ["core.ledger"], "outputs": ["mart.ledger"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "ledger_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "ledger_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "ledger_transform", "data": {"name": "row_count", "value": 48000}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "ledger_transform", "data": {"name": "row_count", "value": 48000}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "ledger_transform", "data": {"message": "Join produced duplicate rows on primary key", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "ledger_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0027 (git)</summary>

```json
{"component": "ledger_transform", "data": {"commit": "850bf1071c", "diff": "- ON a.id=b.id AND a.day=b.day\n+ JOIN b ON a.id=b.id", "message": "simplify join condition"}, "source": "git", "ts": "2026-11-11T04:00:00Z"}
```
</details>
