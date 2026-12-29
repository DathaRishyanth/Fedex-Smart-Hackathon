# INC-52d6e3de: SEV2
**What broke:** error_count alert on invoice_publish (first affected: invoice_transform)
**Why:** Likely trigger: commit 'refactor enrich lookup' on invoice_transform preceded and is linked to: anomalous error_count, error log, failed run, failed task on invoice_transform
**What to change (NOT APPLIED):**
~~~text
Restore only the implicated behavior in invoice_transform / commit baeba7e7b9. Preserve unrelated edits and compare with the last passing revision.
Prior fragment for comparison only: r.get('currency')
~~~
**Confidence:** 0.90 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: currency, enrich; change and errors fit the same failure class; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A git change preceded the first symptom on invoice_transform at 2026-11-11T04:00:00Z: refactor enrich lookup (timing only, not proven causal) (L0027)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- invoice_transform first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include anomalous error_count, error log, failed run, failed task (L0003, L0006, L0024, L0018, L0019)
- downstream invoice_publish showed symptoms afterwards (L0004, L0007, L0025)
- alert received: error_count alert on invoice_publish (L0001)
- Likely trigger: commit 'refactor enrich lookup' on invoice_transform preceded and is linked to: anomalous error_count, error log, failed run, failed task on invoice_transform (L0027, L0024)

## Missing evidence

## Impact and plan
- Failure domain: app_code
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: invoice_publish
- Observed downstream: invoice_publish
- Targets: invoice_transform / commit baeba7e7b9
- Remedy evidence: L0027, L0024
- Prerequisites: Verify the cited version against current state and capture a restore point. Stop on drift. Resolve the cited revision to its repository and affected path before editing. No path was supplied.
- Scope: Review scope: invoice_transform, invoice_publish. Observed downstream symptoms: invoice_publish. Other dependencies are potential exposure only.
- Risk: A partial fix can reintroduce earlier defects or change unrelated behavior. A reversal can break consumers that depend on the newer behavior.
- Validate: Reproduce the failure in isolation. Add a regression test and run CI. Compare the same failed input and a passing control before and after the proposed edit. Check invoice_transform, invoice_publish for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression. Request the stack trace, exact build revision and a minimized failing input. Reproduce it against the last passing build.
- Rollback: Discard the candidate if tests regress. For a separately released change, restore the saved pre-fix build and reconcile any outputs produced since that release.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "invoice_publish", "data": {"name": "error_count_alert", "summary": "error_count alert on invoice_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "invoice_transform", "data": {"criticality": "medium", "inputs": ["stg.invoice"], "outputs": ["core.invoice"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "invoice_publish", "data": {"criticality": "high", "inputs": ["core.invoice"], "outputs": ["mart.invoice"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "invoice_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "invoice_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "invoice_transform", "data": {"name": "error_count", "value": 11}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "invoice_transform", "data": {"name": "error_count", "value": 11}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "invoice_transform", "data": {"message": "Traceback: KeyError 'currency' in enrich step", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "invoice_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0027 (git)</summary>

```json
{"component": "invoice_transform", "data": {"commit": "baeba7e7b9", "diff": "- r.get('currency')\n+ r['currency']", "message": "refactor enrich lookup"}, "source": "git", "ts": "2026-11-11T04:00:00Z"}
```
</details>
