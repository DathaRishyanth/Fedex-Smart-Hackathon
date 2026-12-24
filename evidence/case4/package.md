# case4: SEV4
**What broke:** Outbound manifest unavailable (first affected: gate_eb8c)
**Why:** Likely trigger: config on composer_eb8c at 2026-09-12T07:00:00Z “condensed” preceded “routingprefix required to resolve hub” on gate_eb8c. Intermediate observation “condensed removes the routingprefix”.
**What to change (NOT APPLIED):**
~~~text
Review the evidence and request further investigation if necessary. No change proposed at Level 01.
~~~
**Confidence:** 0.75 (heuristic, not calibrated). Precedence and linked observations across 4 sources. Shared identifiers include condensed, routingprefix. Checks include healthy baseline
**Diagnosis status:** likely_trigger
**Decision:** pending human approval

## Planner interpretation for review
The configuration change may have changed how a value was interpreted, leading to the observed logged condition through the input observation. Shared terms include condensed, routingprefix.
The cited independent observation supports the proposed mechanism.
Evidence L0008, L0007, L0006, L0003
Mode local

## Chain of evidence
- Run inputs and outputs connect composer_eb8c upstream of gate_eb8c. (L0002, L0003, L0004, L0005)
- Severity and dependency scope assessed using retrieved run metadata: no business-critical, SLA or downstream effect seen (L0003, L0005)
- gate_eb8c first showed failed run at 2026-09-12T12:00:00Z. Observed symptoms include error log, failed run (L0005, L0006)
- alert received: Outbound manifest unavailable (L0001)
- Likely trigger: config on composer_eb8c at 2026-09-12T07:00:00Z “condensed” preceded “routingprefix required to resolve hub” on gate_eb8c. Intermediate observation “condensed removes the routingprefix”. (L0008, L0007, L0006, L0003)

## Missing evidence

## Impact and plan
- Failure domain: api_dependency
- Severity: no business-critical, SLA or downstream effect seen
- Potential downstream: none
- Observed downstream: none
- Targets: none
- Risk: A plausible correlation can still be coincidental. Verify before changing any system.
- Validate: Reproduce the symptom before and after any change.
- Rollback: Revert whatever change is made.

## Evidence
<details><summary>L0001 (alerts)</summary>

```json
{"component": "gate_eb8c", "data": {"summary": "Outbound manifest unavailable"}, "source": "alerts", "ts": "2026-09-12T12:02:00Z"}
```
</details>
<details><summary>L0002 (runs)</summary>

```json
{"component": "composer_eb8c", "data": {"inputs": ["raw"], "outputs": ["segments"], "status": "success"}, "source": "runs", "ts": "2026-09-12T04:15:00Z"}
```
</details>
<details><summary>L0003 (runs)</summary>

```json
{"component": "gate_eb8c", "data": {"inputs": ["segments"], "outputs": ["manifest"], "status": "success"}, "source": "runs", "ts": "2026-09-12T04:30:00Z"}
```
</details>
<details><summary>L0004 (runs)</summary>

```json
{"component": "composer_eb8c", "data": {"inputs": ["raw"], "outputs": ["segments"], "status": "success"}, "source": "runs", "ts": "2026-09-12T11:45:00Z"}
```
</details>
<details><summary>L0005 (runs)</summary>

```json
{"component": "gate_eb8c", "data": {"inputs": ["segments"], "outputs": ["manifest"], "status": "failed"}, "source": "runs", "ts": "2026-09-12T12:00:00Z"}
```
</details>
<details><summary>L0006 (logs)</summary>

```json
{"component": "gate_eb8c", "data": {"message": "routingprefix required to resolve hub", "severity": "ERROR"}, "source": "logs", "ts": "2026-09-12T12:01:00Z"}
```
</details>
<details><summary>L0007 (source_data)</summary>

```json
{"component": "composer_eb8c", "data": {"observation": "condensed removes the routingprefix"}, "source": "source_data", "ts": "2026-09-12T09:15:00Z"}
```
</details>
<details><summary>L0008 (config)</summary>

```json
{"component": "composer_eb8c", "data": {"key": "label_style", "new": "condensed", "old": "full_text", "resource": "composer"}, "source": "config", "ts": "2026-09-12T07:00:00Z"}
```
</details>
