# INC-e5e72beb: SEV1
**What broke:** error_count alert on weather_publish (first affected: weather_ingest)
**Why:** Likely trigger: config client_settings.parallel_requests 5 -&gt; 80 on weather_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on weather_ingest
**What to change (NOT APPLIED):**
~~~text
Restore client_settings.parallel_requests on weather_ingest through IaC.
Proposed change (not applied):
- 80
+ 5
~~~
**Confidence:** 0.75 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: requests; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A config change preceded the first symptom on weather_ingest at 2026-11-11T04:00:00Z: client_settings.parallel_requests (timing only, not proven causal) (L0029)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- weather_ingest first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include anomalous error_count, error log, failed run, failed task (L0002, L0005, L0024, L0018, L0019)
- downstream weather_publish showed symptoms afterwards (L0004, L0007, L0025)
- downstream weather_transform showed symptoms afterwards (L0003, L0006, L0026)
- alert received: error_count alert on weather_publish (L0001)
- Likely trigger: config client_settings.parallel_requests 5 -&gt; 80 on weather_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on weather_ingest (L0029, L0024)

## Missing evidence

## Impact and plan
- Failure domain: api_dependency
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: weather_publish, weather_transform
- Observed downstream: weather_publish, weather_transform
- Targets: weather_ingest: client_settings.parallel_requests
- Risk: Slower throughput may miss SLAs.
- Validate: In staging, apply the proposal and re-run weather_ingest, then weather_transform, weather_publish. Replay traffic in staging below the limit. Confirm the original symptom is gone.
- Rollback: Set client_settings.parallel_requests back to 80.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "weather_publish", "data": {"name": "error_count_alert", "summary": "error_count alert on weather_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "weather_ingest", "data": {"criticality": "medium", "inputs": ["raw.weather_src"], "outputs": ["stg.weather"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "weather_transform", "data": {"criticality": "medium", "inputs": ["stg.weather"], "outputs": ["core.weather"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "weather_publish", "data": {"criticality": "high", "inputs": ["core.weather"], "outputs": ["mart.weather"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0005 (orchestrator)</summary>

```json
{"component": "weather_ingest", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "weather_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "weather_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "weather_ingest", "data": {"name": "error_count", "value": 200}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "weather_ingest", "data": {"name": "error_count", "value": 200}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "weather_ingest", "data": {"message": "429 Too Many Requests: rate limit exceeded", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "weather_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0026 (logs)</summary>

```json
{"component": "weather_transform", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0029 (config)</summary>

```json
{"component": "weather_ingest", "data": {"actor": "[REDACTED]", "key": "parallel_requests", "new": "80", "old": "5", "resource": "client_settings"}, "source": "config", "ts": "2026-11-11T04:00:00Z"}
```
</details>
