# SignalTrace | FedEx SMART Hackathon, Level 02

**Team NotEnWCores · Shaastra 2027 · IIT Madras**

An on-call engineer sees departure totals stop updating. SignalTrace traces that symptom upstream, tests competing explanations and proposes a change to one encoder setting. The engineer can approve the recommendation, reject it or request more investigation. The agent cannot apply changes.

[Design document](SignalTrace_Level02_Design.pdf) · [Live demo guide](docs/DEMO.md) · [Example approval package](results/clock/package.md) · [JSON](results/clock/package.json) · [Trace](results/clock/trace.json) · [Usage](USAGE.md) · [Validation](docs/VALIDATION.md)

## Review without installing

[Download the Level 02 branch](https://github.com/DathaRishyanth/Fedex-Smart-Hackathon/archive/refs/heads/level02-submission.zip), extract it, then open **results/index.html** in a browser. Choose **clock → Review**. Evidence IDs open the underlying records. The browser downloads a separate JSON receipt when the reviewer enters initials, selects a decision and confirms. All 35 included reports use synthetic data. The agent's package always stays pending.

## Run locally

Use Python 3.10+ with pip and Git. Python 3.12 was tested. Setup creates a virtual environment, installs the package and tests, runs pytest, and checks for fixture-specific strings. Run from the repository root. Package installation needs a configured Python package source. No cloud credentials are needed.

| Step | Windows PowerShell | Linux or macOS |
|---|---|---|
| One-command setup | `.\setup.ps1` | `sh setup.sh` |
| Activate | `.\.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |
| Live SQLite demo with recorded decisions | `python -X utf8 demo.py` | `python -X utf8 demo.py` |
| Live SQLite demo with new local inference | `python -X utf8 demo.py --model qwen3:4b` | `python -X utf8 demo.py --model qwen3:4b` |

The demo starts a separate producer, reads its completed SQLite snapshot and opens the review. Add `--no-browser` to print the location on a headless machine. Offline replay checks the current evidence, prompts, choices and controller state before accepting the recorded selectors. It cannot investigate a new bundle. For new inference, start a trusted local Ollama service with external forwarding disabled. Provision Qwen3 4B in advance with `ollama pull qwen3:4b` where permitted. Check the model with `ollama list`.

## Run on new incident data

Use an authorized, pre-redacted [version 1 bundle](docs/BUNDLE.md) or compatible SQLite snapshot. Keep reports outside the data source in a fresh directory. The live CPU profile uses the same planner as Level 01 and now always generates Level 02 recommendations.

```sh
python -X utf8 run_ollama_cpu_v6.py --model qwen3:4b --probe-only
python -X utf8 run_ollama_cpu_v6.py examples/clock --model qwen3:4b --out out/live-clock
python -X utf8 -m agent.review out/live-clock
```

For a model-free investigation of a new bundle, use `python -X utf8 -m agent.cli scenarios_heldout/ho-01 --llm none --out out/offline`. The baseline relies on class signals, matching terms, chronology and negative checks. Its evidence selection can differ from the model's.

For a directory containing one normalized subdirectory per incident, run `python -X utf8 round2.py --incoming my_bundles --out out/evaluation --model qwen3:4b`. Omit the model for the baseline. The batch stops on a failed run so incomplete results cannot pass as a complete submission. Keep any private evaluation outputs outside version control. The agent focuses on the most recent connected alert group in each bundle.

## Review and verify

Each result directory contains the report, JSON and Markdown packages, ledger, hypotheses, step trace and connector audit. Live CPU runs also record model settings and preflight usage. In the report, review the target, prerequisites, impact, risk, validation and rollback. Choose a decision and download the JSON receipt. Verify the local copy against the original evidence as follows, replacing the second path with the downloaded receipt.

```sh
python -X utf8 -m agent.review results/clock review.json
```

The verifier checks the receipt schema and the fingerprint of the package, ledger, hypotheses and trace. It cannot authenticate initials or enforce a unique decision across browser sessions. Route the receipt through an authenticated review system for real use. A request for more investigation ends this run. An operator may supply additional evidence for a separate investigation. No connector accepts a decision as an execution request.

## Reproduce the delivered examples

```sh
python -X utf8 verify_release.py
python -X utf8 round2.py --out out/rebuilt
python -X utf8 verify_submission.py
python -X utf8 -m pytest -q
python -X utf8 eval/check_hardcoding.py
```

The first command checks the distribution and the included reports. The second command rebuilds five Qwen decision replays and 30 baseline cases, checks their exports and creates a local review index and usage file. Timestamps, elapsed times and review fingerprints change across reruns. The third command independently cross-checks Level 01 CPU decisions. Archived inputs and inference records under `evidence/` support replay only. Round 2 results are under `results/`.

## How the system works

- **Observe and detect.** Group alerts by time and connected run inputs and outputs. Check errors, task failures and persistent metric deviations. Identify the first observed failure and estimate severity from criticality, SLA and spread.
- **Investigate and diagnose.** A local planner selects scoped reads, proposes an evidence path, challenges it with a control and can revise its hypothesis. Python verifies chronology, retrieved excerpts, identifiers or typed bounds, contradictions and competing explanations. Confidence measures rule support. It is uncalibrated.
- **Recommend and stop.** The policy in [propose.py](agent/remediation/propose.py) consumes the verified trigger and masked evidence. Direct advice requires a cited likely trigger and a score of at least 0.60. It limits code advice to the implicated behavior, treats protected configuration as a security review, and requests evidence when the cause or prior value is unavailable. Remediation uses no additional model calls.
- **Extend.** Nine [playbooks](playbooks/) and a generic fallback cover the challenge. See [adding a class](docs/ADDING_A_CLASS.md), [local model details](docs/CPU_V6.md), [attribution](LICENSES.md) and [limitations](docs/VALIDATION.md).

The test data are synthetic. No FedEx production service, organiser-hidden input or hosted inference service was used to generate the included Level 02 reports.
