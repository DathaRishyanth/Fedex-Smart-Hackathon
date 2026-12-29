# INC-4e5f021c: SEV2
**What broke:** row_count alert on trades_publish (first affected: trades_transform)
**Why:** not confirmed
**What to change (NOT APPLIED):**
~~~text
Hold changes. Request a matched healthy control and evidence linking the first failure to a specific change.
~~~
**Confidence:** 0.45 (heuristic, not calibrated). no hypothesis reached the confirmation threshold
**Diagnosis status:** inconclusive
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A config change preceded the first symptom on trades_transform at 2026-11-11T04:00:00Z: host_time.ntp_server (timing only, not proven causal) (L0028)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established (L0003, L0004)
- trades_transform first showed failed run at 2026-11-11T06:01:00Z. Observed symptoms include anomalous row_count, error log, failed run, failed task (L0003, L0006, L0024, L0018, L0019)
- downstream trades_publish showed symptoms afterwards (L0004, L0007, L0025)
- alert received: row_count alert on trades_publish (L0001)

## Missing evidence
- a direct link between the symptom and: Likely trigger: config host_time.ntp_server internal -&gt; none on trades_transform preceded and is linked to: anomalous row_count, error log, failed run, failed task on trades_transform
- a direct link between the symptom and: Likely trigger: config labels.owner team-a -&gt; team-b on trades_ingest preceded and is linked to: anomalous row_count, error log, failed run, failed task on trades_transform

## Impact and plan
- Failure domain: generic
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established
- Potential downstream: trades_publish
- Observed downstream: trades_publish
- Targets: none
- Remedy evidence: L0001, L0003, L0004, L0006, L0007, L0018, L0019, L0024, L0025, L0028
- Prerequisites: Request a matched healthy control and evidence linking the first failure to a specific change. a direct link between the symptom and: Likely trigger: config host_time.ntp_server internal -&gt; none on trades_transform preceded and is linked to: anomalous row_count, error log, failed run, failed task on trades_transform a direct link between the symptom and: Likely trigger: config labels.owner team-a -&gt; team-b on trades_ingest preceded and is linked to: anomalous row_count, error log, failed run, failed task on trades_transform
- Scope: Review scope: trades_transform, trades_publish. Observed downstream symptoms: trades_publish. Other dependencies are potential exposure only.
- Risk: Changing an unverified cause could extend the outage. Acting before attribution may obscure the cause.
- Validate: Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.
- Rollback: No change proposed. Preserve the current baseline and evidence for comparison.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "trades_publish", "data": {"name": "row_count_alert", "summary": "row_count alert on trades_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "trades_transform", "data": {"criticality": "medium", "inputs": ["stg.trades"], "outputs": ["core.trades"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "trades_publish", "data": {"criticality": "high", "inputs": ["core.trades"], "outputs": ["mart.trades"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "trades_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "trades_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "trades_transform", "data": {"name": "row_count", "value": 900}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "trades_transform", "data": {"name": "row_count", "value": 900}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "trades_transform", "data": {"message": "Watermark advanced ahead of wall clock; events discarded as late", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "trades_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0028 (config)</summary>

```json
{"component": "trades_transform", "data": {"actor": "[REDACTED]", "key": "ntp_server", "new": "none", "old": "internal", "resource": "host_time"}, "source": "config", "ts": "2026-11-11T04:00:00Z"}
```
</details>
