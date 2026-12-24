# Interpreting the evaluation

The two fixture suites have been inspected during development. Both are regression data. The harness copies each bundle without expected.json and reads labels separately after investigation. The baseline exports and the offline demo are separate.

- Detection compares incident flags. Component compares the first affected component with the fixture's root_component. These can differ from the actual origin in an upstream incident.
- Class accuracy excludes null labels. Unknown fixture categories may appropriately route to generic.
- The inherited keyword check considers a claim correct when a confirmable case matches component, includes an expected keyword and excludes forbidden ones. It counts proximate errors and possible triggers. Do not call that rate root-cause accuracy.
- The comparison command also counts keyword matches limited to likely triggers, all confirmable cases, abstentions by outcome, interrupted runs, denials, usage and elapsed time. Keyword matches cannot establish causal truth. The legacy Brier calculation is conditional on a claim and uses an uncalibrated score.
- Repeat counts multiply the number of planner runs. Compare rates using the correct denominators. Inspect per-run packages and review disagreements manually. Preserve the exact model weights, server settings and version alongside the outputs.

For a true generalization study freeze code and prompts first. Obtain unseen, independently labelled cases. Include healthy runs, sparse data, missing sources, contradictory timing, novel vocabulary, unrelated contemporaneous changes and multiple plausible causes. Have reviewers label suspected origin separately from first observed failure. Grade exact trigger and component, supported-claim precision, coverage across all confirmable incidents, false attributions, safe abstention, citation validity, latency and cost. A live result requires an actual approved model service.
