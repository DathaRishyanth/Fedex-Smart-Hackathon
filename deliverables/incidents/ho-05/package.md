# INC-e6f0a1fb: SEV1
**What broke:** alert on vault_serve (first affected: vault_load)
**Why:** Likely trigger: config tls_bundle.certificate current -&gt; previous on vault_load preceded and is linked to: error log, failed run on vault_load
**What to change (NOT APPLIED):**
~~~text
Restore tls_bundle.certificate on vault_load through IaC.
Proposed change (not applied):
- previous
+ current
~~~
**Confidence:** 0.90 (heuristic, not calibrated). precedes first symptom; error text shares terms with the change: certificate; change and errors fit the same failure class; only change in scope
**Diagnosis status:** likely_trigger
**Decision:** pending human approval
Mode deterministic

## Chain of evidence
- A config change preceded the first symptom on vault_load at 2026-11-11T03:00:00Z: tls_bundle.certificate (timing only, not proven causal) (L0009)
- Severity and dependency scope assessed using retrieved run metadata: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it (L0002, L0003, L0004)
- vault_load first showed failed run at 2026-11-11T06:00:00Z. Observed symptoms include error log, failed run (L0002, L0008)
- downstream vault_model showed symptoms afterwards (L0003)
- downstream vault_serve showed symptoms afterwards (L0004)
- alert received: alert on vault_serve (L0001)
- Likely trigger: config tls_bundle.certificate current -&gt; previous on vault_load preceded and is linked to: error log, failed run on vault_load (L0009, L0008)

## Missing evidence

## Impact and plan
- Failure domain: auth_connectivity
- Severity: a high-criticality job is in the blast radius; a failed job has an SLA at risk; breach not established; 2 downstream jobs depend on it
- Potential downstream: vault_model, vault_serve
- Observed downstream: vault_model, vault_serve
- Targets: vault_load: tls_bundle.certificate
- Risk: Over-granting widens access.
- Validate: In staging, apply the proposal and re-run vault_load, then vault_model, vault_serve. Test the call with the same identity in staging. Confirm the original symptom is gone.
- Rollback: Set tls_bundle.certificate back to previous.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "vault_serve", "data": {"name": "job_alert", "summary": "alert on vault_serve"}, "source": "alerts", "ts": "2026-11-11T06:40:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "vault_load", "data": {"criticality": "medium", "inputs": ["src.vault"], "outputs": ["tmp.vault"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:00:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "vault_model", "data": {"criticality": "medium", "inputs": ["tmp.vault"], "outputs": ["dw.vault"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:01:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "vault_serve", "data": {"criticality": "high", "inputs": ["dw.vault"], "outputs": ["rpt.vault"], "sla_deadline": "2026-11-11T08:00:00Z", "status": "failed"}, "source": "runs", "ts": "2026-11-11T06:02:00Z"}
```
</details>
<details><summary>L0008 (logs)</summary>

```json
{"component": "vault_load", "data": {"message": "handshake rejected: certificate no longer valid", "severity": "ERROR"}, "source": "logs", "ts": "2026-11-11T06:05:00Z"}
```
</details>
<details><summary>L0009 (config)</summary>

```json
{"component": "vault_load", "data": {"actor": "[REDACTED]", "key": "certificate", "new": "previous", "old": "current", "resource": "tls_bundle"}, "source": "config", "ts": "2026-11-11T03:00:00Z"}
```
</details>
