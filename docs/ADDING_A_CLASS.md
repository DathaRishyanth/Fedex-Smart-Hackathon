# Extending the investigation

For a new failure class, add one JSON file under `playbooks/` conforming to `schemas/playbook.schema.json`. Supply a unique class name, a title, class-level signals, an evidence checklist, typical hypotheses and a remediation template with risk, isolated validation guidance and an investigation question. The loader discovers the file and adds its class to the planner's selectable domains. Signals contribute to triage hints only in model mode. Weak or tied signals use the generic template.

A new mechanism may already be testable with existing sources. Provide a representative incident, a plausible confounder, a missing-data case and a renamed variant. Require provenance, a successful disconfirmation attempt or an explicit gap, stable component selection and no mutations. Run the tests and paired comparison. Avoid copying log messages, IDs or expected answers into prompts and playbooks.

The optional investigation field supplies the next evidence request when a change is unsafe. The shared policy selects targets, actions and rollback wording from verified evidence. Do not add incident-specific rules.

A new **source** needs more than a playbook. Add an explicit read-only connector contract, validation, manifest and ledger source enums, model visibility rules and relevant evidence tests. New quantitative semantics require a deterministic check with negative and boundary cases. Never accept a query language, URL, filesystem path or arbitrary code from the model.
