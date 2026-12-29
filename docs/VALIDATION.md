# Validation and limits

The 35 Level 02 runs in [the usage file](../results/usage.json) cover synthetic inputs. The two regression suites were visible during development. No result measures performance on unseen judge data.

## What was checked

| Check | Outcome |
|---|---|
| Python regression suite | 246 tests passed, including the original 227 and 19 Level 02 checks. Some planner tests simulate replies. |
| Five recorded CPU investigations | All 31 saved planner choices and 36 reads reproduced. The healthy case skipped planning. |
| Thirty baseline fixtures | Incident status and first affected component matched 30/30 labels. Domain matched 26/29 non-null labels. Two unknown labels and one unseen clock-skew label routed to generic. |
| Attribution | 12 of 26 fixtures marked confirmable yielded a likely trigger meeting the fixture keyword and component check. Other outputs include possible triggers and proximate failures. Keyword matching cannot prove a cause. |
| Human review | Chromium downloaded and verified three decision types. All 35 reports passed local evidence-link and 375-pixel width checks. |
| Safety | The tests exercise read-only SQLite, denied writes, masked inputs, prompt injection, unsupported claims, invalid decisions, modified evidence, missing values and changed review packages. |
| Fixture scan | The static scanner compares source and prompts against fixture identifiers and error messages. This is a limited check for literal matches. |

## Outcome counts

The 35 reports contain 7 code recommendations, 6 configuration recommendations, 1 access review, 19 requests for investigation and 2 monitoring recommendations. A likely trigger alone is insufficient for an edit. One case only indicates that a setting was previously present, so its value is requested instead of invented.

## Limits

The planner needs normalized data and reliable timestamps, with one principal incident per input. A missing upstream edge, a new mechanism or simultaneous faults can defeat attribution. The score is a heuristic. A scoped code recommendation may identify a commit without a path if the export omits that path. Validate any candidate against the current revision and an isolated control before considering a separate deployment.

Redaction is pattern-based. Pre-redact exports, mount inputs read-only, isolate the process and trust only a local model server with remote forwarding disabled. Python audit hooks provide defense in depth. The HTML receipt is a portable decision record, with no identity service, signature authority or write-back integration. The verifier checks the recorded content against the supplied run. Use trusted storage for the original exports.
