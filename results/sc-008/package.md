# INC-721c9525: SEV1
**What broke:** error_count alert on media_publish (first affected: media_ingest)
**Why:** Proximate cause only: media_ingest failed with: 503 service unavailable: backendError from storage region (the underlying trigger is not established)
**What to change (NOT APPLIED):**
~~~text
Hold changes. Check regional service health, quota history and latency against an unaffected region. Escalate to the service owner if degradation persists.
~~~
**Confidence:** 0.60 (heuristic, not calibrated). the error states a cause; no linked change found
**Diagnosis status:** proximate_only
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- media_ingest first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include anomalous error_count, error log, failed run, failed task (L0002, L0005, L0024, L0018, L0019)
- downstream media_publish showed symptoms afterwards (L0004, L0007, L0025)
- downstream media_transform showed symptoms afterwards (L0003, L0006, L0026)
- alert received: error_count alert on media_publish (L0001)
- Proximate cause only: media_ingest failed with: 503 service unavailable: backendError from storage region (the underlying trigger is not established) (L0024)

## Missing evidence
- what triggered the error: no linked change was found

## Impact and plan
- Failure domain: gcp_service
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: media_publish, media_transform
- Observed downstream: media_publish, media_transform
- Targets: none
- Remedy evidence: L0024
- Prerequisites: Check regional service health, quota history and latency against an unaffected region. Escalate to the service owner if degradation persists. what triggered the error: no linked change was found
- Scope: Review scope: media_ingest, media_transform, media_publish. Observed downstream symptoms: media_publish, media_transform. Other dependencies are potential exposure only.
- Risk: A capacity or routing change can increase cost or move load to another constrained region. Acting before attribution may obscure the cause.
- Validate: Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.
- Rollback: No change proposed. Preserve the current baseline and evidence for comparison.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "media_publish", "data": {"name": "error_count_alert", "summary": "error_count alert on media_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "media_ingest", "data": {"criticality": "medium", "inputs": ["raw.media_src"], "outputs": ["stg.media"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "media_transform", "data": {"criticality": "medium", "inputs": ["stg.media"], "outputs": ["core.media"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "media_publish", "data": {"criticality": "high", "inputs": ["core.media"], "outputs": ["mart.media"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0005 (orchestrator)</summary>

```json
{"component": "media_ingest", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "media_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "media_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "media_ingest", "data": {"name": "error_count", "value": 30}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "media_ingest", "data": {"name": "error_count", "value": 30}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "media_ingest", "data": {"message": "503 service unavailable: backendError from storage region", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "media_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0026 (logs)</summary>

```json
{"component": "media_transform", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
