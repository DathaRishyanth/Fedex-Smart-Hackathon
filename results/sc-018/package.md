# INC-a23bec3f: SEV1
**What broke:** error_count alert on media2_publish (first affected: media2_ingest)
**Why:** Likely trigger: commit 'bump parser library' on media2_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on media2_ingest
**What to change (NOT APPLIED):**
~~~text
Restore only the implicated behavior in media2_ingest / commit 4e46f2863e. Preserve unrelated edits and compare with the last passing revision.
Prior fragment for comparison only: parser==2.1
~~~
**Confidence:** 0.90 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: library, parser; change and errors fit the same failure class; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A git change preceded the first symptom on media2_ingest at 2026-11-11T04:00:00Z: bump parser library (timing only, not proven causal) (L0028)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- media2_ingest first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include anomalous error_count, error log, failed run, failed task (L0002, L0005, L0024, L0018, L0019)
- downstream media2_publish showed symptoms afterwards (L0004, L0007, L0025)
- downstream media2_transform showed symptoms afterwards (L0003, L0006, L0026)
- alert received: error_count alert on media2_publish (L0001)
- Likely trigger: commit 'bump parser library' on media2_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on media2_ingest (L0028, L0024)

## Missing evidence

## Impact and plan
- Failure domain: app_code
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: media2_publish, media2_transform
- Observed downstream: media2_publish, media2_transform
- Targets: media2_ingest / commit 4e46f2863e
- Remedy evidence: L0028, L0024
- Prerequisites: Verify the cited version against current state and capture a restore point. Stop on drift. Resolve the cited revision to its repository and affected path before editing. No path was supplied.
- Scope: Review scope: media2_ingest, media2_transform, media2_publish. Observed downstream symptoms: media2_publish, media2_transform. Other dependencies are potential exposure only.
- Risk: A partial fix can reintroduce earlier defects or change unrelated behavior. A reversal can break consumers that depend on the newer behavior.
- Validate: Reproduce the failure in isolation. Add a regression test and run CI. Compare the same failed input and a passing control before and after the proposed edit. Check media2_ingest, media2_transform, media2_publish for successful runs, correct totals, no duplicates and on-time delivery. Reject on any regression. Request the stack trace, exact build revision and a minimized failing input. Reproduce it against the last passing build.
- Rollback: Discard the candidate if tests regress. For a separately released change, restore the saved pre-fix build and reconcile any outputs produced since that release.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "media2_publish", "data": {"name": "error_count_alert", "summary": "error_count alert on media2_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "media2_ingest", "data": {"criticality": "medium", "inputs": ["raw.media2_src"], "outputs": ["stg.media2"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "media2_transform", "data": {"criticality": "medium", "inputs": ["stg.media2"], "outputs": ["core.media2"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "media2_publish", "data": {"criticality": "high", "inputs": ["core.media2"], "outputs": ["mart.media2"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0005 (orchestrator)</summary>

```json
{"component": "media2_ingest", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "media2_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "media2_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "media2_ingest", "data": {"name": "error_count", "value": 44}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "media2_ingest", "data": {"name": "error_count", "value": 44}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "media2_ingest", "data": {"message": "Unhandled exception: TypeError in parser after library upgrade", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "media2_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0026 (logs)</summary>

```json
{"component": "media2_transform", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0028 (git)</summary>

```json
{"component": "media2_ingest", "data": {"commit": "4e46f2863e", "diff": "- parser==2.1\n+ parser==3.0", "message": "bump parser library"}, "source": "git", "ts": "2026-11-11T04:00:00Z"}
```
</details>
