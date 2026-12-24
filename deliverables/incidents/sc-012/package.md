# INC-ff3d7d9e: SEV1
**What broke:** error_count alert on iot_publish (first affected: iot_ingest)
**Why:** Likely trigger: config job_env.SINK_URI set -&gt; unset on iot_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on iot_ingest
**What to change (NOT APPLIED):**
~~~text
Restore job_env.SINK_URI on iot_ingest through IaC.
Proposed change (not applied):
- unset
+ set
~~~
**Confidence:** 0.90 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: sink, sink_uri; change and errors fit the same failure class; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A config change preceded the first symptom on iot_ingest at 2026-11-11T04:00:00Z: job_env.SINK_URI (timing only, not proven causal) (L0029)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- iot_ingest first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include anomalous error_count, error log, failed run, failed task (L0002, L0005, L0024, L0018, L0019)
- downstream iot_publish showed symptoms afterwards (L0004, L0007, L0025)
- downstream iot_transform showed symptoms afterwards (L0003, L0006, L0026)
- alert received: error_count alert on iot_publish (L0001)
- Likely trigger: config job_env.SINK_URI set -&gt; unset on iot_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on iot_ingest (L0029, L0024)

## Missing evidence

## Impact and plan
- Failure domain: infra_config
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: iot_publish, iot_transform
- Observed downstream: iot_publish, iot_transform
- Targets: iot_ingest: job_env.SINK_URI
- Risk: Drift if edited outside IaC.
- Validate: In staging, apply the proposal and re-run iot_ingest, then iot_transform, iot_publish. Plan the IaC change and deploy to staging. Confirm the original symptom is gone.
- Rollback: Set job_env.SINK_URI back to unset.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "iot_publish", "data": {"name": "error_count_alert", "summary": "error_count alert on iot_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "iot_ingest", "data": {"criticality": "medium", "inputs": ["raw.iot_src"], "outputs": ["stg.iot"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "iot_transform", "data": {"criticality": "medium", "inputs": ["stg.iot"], "outputs": ["core.iot"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "iot_publish", "data": {"criticality": "high", "inputs": ["core.iot"], "outputs": ["mart.iot"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0005 (orchestrator)</summary>

```json
{"component": "iot_ingest", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "iot_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "iot_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "iot_ingest", "data": {"name": "error_count", "value": 18}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "iot_ingest", "data": {"name": "error_count", "value": 18}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "iot_ingest", "data": {"message": "Invalid configuration: missing environment variable SINK_URI", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "iot_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0026 (logs)</summary>

```json
{"component": "iot_transform", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0029 (config)</summary>

```json
{"component": "iot_ingest", "data": {"actor": "[REDACTED]", "key": "SINK_URI", "new": "unset", "old": "set", "resource": "job_env"}, "source": "config", "ts": "2026-11-11T04:00:00Z"}
```
</details>
