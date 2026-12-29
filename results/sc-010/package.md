# INC-9261ceef: SEV1
**What broke:** error_count alert on crm_publish (first affected: crm_ingest)
**Why:** Possible trigger: config firewall_rule.egress_port 5432 -&gt; none on crm_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on crm_ingest
**What to change (NOT APPLIED):**
~~~text
Hold changes. Obtain a redacted denial event and compare effective permissions, network policy and certificate validity for the failing identity.
~~~
**Confidence:** 0.60 (heuristic, not calibrated). precedes first symptom; change and errors fit the same failure class; only change in scope
**Diagnosis status:** possible_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A config change preceded the first symptom on crm_ingest at 2026-11-11T04:00:00Z: firewall_rule.egress_port (timing only, not proven causal) (L0029)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- crm_ingest first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include anomalous error_count, error log, failed run, failed task (L0002, L0005, L0024, L0018, L0019)
- downstream crm_publish showed symptoms afterwards (L0004, L0007, L0025)
- downstream crm_transform showed symptoms afterwards (L0003, L0006, L0026)
- alert received: error_count alert on crm_publish (L0001)
- Possible trigger: config firewall_rule.egress_port 5432 -&gt; none on crm_ingest preceded and is linked to: anomalous error_count, error log, failed run, failed task on crm_ingest (L0029, L0024)

## Missing evidence
- direct mechanism linking the change to the failure; class and timing alone are not enough

## Impact and plan
- Failure domain: auth_connectivity
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: crm_publish, crm_transform
- Observed downstream: crm_publish, crm_transform
- Targets: none
- Remedy evidence: L0029, L0024
- Prerequisites: Obtain a redacted denial event and compare effective permissions, network policy and certificate validity for the failing identity. direct mechanism linking the change to the failure; class and timing alone are not enough
- Scope: Review scope: crm_ingest, crm_transform, crm_publish. Observed downstream symptoms: crm_publish, crm_transform. Other dependencies are potential exposure only.
- Risk: Restoring a superseded rule may widen access. Acting before attribution may obscure the cause.
- Validate: Compare a failing run and a healthy control for the same input. Require a reproducible mechanism before proposing an edit.
- Rollback: No change proposed. Preserve the current baseline and evidence for comparison.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "crm_publish", "data": {"name": "error_count_alert", "summary": "error_count alert on crm_publish"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "crm_ingest", "data": {"criticality": "medium", "inputs": ["raw.crm_src"], "outputs": ["stg.crm"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "crm_transform", "data": {"criticality": "medium", "inputs": ["stg.crm"], "outputs": ["core.crm"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "crm_publish", "data": {"criticality": "high", "inputs": ["core.crm"], "outputs": ["mart.crm"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0005 (orchestrator)</summary>

```json
{"component": "crm_ingest", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0006 (orchestrator)</summary>

```json
{"component": "crm_transform", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0007 (orchestrator)</summary>

```json
{"component": "crm_publish", "data": {"detail": "run finished", "state": "failed"}, "source": "orchestrator", "ts": "2026-11-11T06:03:00Z"}
```
</details>
<details><summary>L0018 (metrics)</summary>

```json
{"component": "crm_ingest", "data": {"name": "error_count", "value": 22}, "source": "metrics", "ts": "2026-11-11T06:10:00Z"}
```
</details>
<details><summary>L0019 (metrics)</summary>

```json
{"component": "crm_ingest", "data": {"name": "error_count", "value": 22}, "source": "metrics", "ts": "2026-11-11T06:30:00Z"}
```
</details>
<details><summary>L0024 (logs)</summary>

```json
{"component": "crm_ingest", "data": {"message": "Connection timed out reaching source database", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0025 (logs)</summary>

```json
{"component": "crm_publish", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0026 (logs)</summary>

```json
{"component": "crm_transform", "data": {"message": "upstream_failed: dependency did not complete", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:20:00Z"}
```
</details>
<details><summary>L0029 (config)</summary>

```json
{"component": "crm_ingest", "data": {"actor": "[REDACTED]", "key": "egress_port", "new": "none", "old": "5432", "resource": "firewall_rule"}, "source": "config", "ts": "2026-11-11T04:00:00Z"}
```
</details>
