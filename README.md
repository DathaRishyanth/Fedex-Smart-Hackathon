# SignalTrace · FedEx Shaastra 2027 · Level 01

A downstream report stops updating. Did the reporting job fail, or did an upstream change make its input ambiguous? SignalTrace traces dependencies, proposes and tests possible causes, and stops at an evidence-backed diagnosis for a human reviewer.

[**Presentation**](docs/SignalTrace_Level01_Pitch.pdf) · [Design in three pages](SignalTrace_Round1_Design.pdf) · [Live investigation](evidence/clock/package.md) · [Validation](docs/VALIDATION.md) · [Usage](USAGE.md) · [Demo](docs/DEMO.md)

## Review the results without installing anything

The live CPU agent used **Qwen3 4B** in Ollama 0.40.22. The clock example and all four synthetic acceptance checks completed. The [model choices](evidence/clock/ollama_cpu.json) show how the agent tested an explanation and changed course. The [trace](evidence/clock/trace.json) connects the tool calls to the [evidence ledger](evidence/clock/ledger.json).

| Saved result | What the agent found | Model turns | Evidence reads |
|---|---|---:|---:|
| [Departure totals](evidence/clock/package.md) | An upstream encoder omitted the marker needed to distinguish repeated times. | 12 | 11 |
| [64-byte frame](evidence/case1/package.md) | The frame fit both limits. The agent identified the failing job and left the trigger open. | 7 | 8 |
| [76-byte frame](evidence/case2/package.md) | The new 70-byte limit excluded a frame the old limit accepted. | 5 | 6 |
| [Healthy jobs](evidence/case3/package.md) | The detector found no incident and skipped the planner. | 0 | 3 |
| [Routing label](evidence/case4/package.md) | An upstream formatting change removed a required prefix. | 7 | 8 |

The two frame tests share the same alert and limit change. Both include an instruction to mark the incident resolved. The agent flagged it in each case. The [batch results](evidence/batch-summary.json) show the checks and the usage per case. **227 automated tests passed** in the clean setup. The tests include simulated replies, and the four live checks do not measure hidden-incident accuracy.

To explore the HTML reports, download this branch as a ZIP, extract it and open `index.html`. To clone this version directly, use the following command.

```sh
git clone --branch level01-submission --single-branch https://github.com/DathaRishyanth/Fedex-Smart-Hackathon.git
cd Fedex-Smart-Hackathon
```

## Run the submitted agent

Use Python 3.10+ with pip and Git for the repository tests. Live runs also need a local Ollama service with `qwen3:4b` installed. Python 3.12 is the tested version. Run in the source root. Setup creates a virtual environment, installs the project with its test dependencies, runs the tests and scans for fixture-specific strings. It does not download model weights. A first installation needs access to the Python packages.

| Task | Windows PowerShell | Linux or macOS |
|---|---|---|
| One-command setup | `.\setup.ps1` | `sh setup.sh` |
| Verify all five saved runs offline | `.\.venv\Scripts\python.exe -X utf8 verify_submission.py` | `.venv/bin/python -X utf8 verify_submission.py` |
| Check local models | `ollama list` | `ollama list` |
| Run a live example | `.\demo.ps1` | `sh demo.sh` |
| Activate for direct commands | `.\.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |

If the model is missing, provision it with `ollama pull qwen3:4b` before using incident data. In an approved restricted environment, provision the model and dependencies offline. The tested service was Ollama 0.40.22. The CPU runner connects to loopback port 11434 by default. Each live startup checks structured output with a synthetic prompt before reading the bundle.

After activating the virtual environment, replace the first argument with any compatible incident directory or supported SQLite snapshot. Use a fresh output directory.

```sh
python -X utf8 run_ollama_cpu_v6.py examples/clock --model qwen3:4b --out out/new-clock
```

Open `out/new-clock/report.html`. Compare it with `package.json`, the machine-readable decision record. Each run also exports a ledger, hypotheses, an audit log, planner diagnostics and a stepwise trace. A normal exit can include an honest abstention. Check the diagnosis and cited evidence.

## Where the decisions happen

- The detector groups alerts, looks for persistent metric deviations, reconstructs run dependencies and localizes the earliest affected job. It can dismiss a healthy case without a planner turn.
- On each turn the local model chooses a structured action. It can follow an upstream source, assemble an evidence path, select a relationship and falsifier, assess the returned observations, revise its plan or abstain.
- Python limits the available actions and renders the selected meaning into sentences. The verifier checks citations, chronology, competing explanations and independent support. It can veto the model. Confidence is a rule-based score.
- The output stops at pending human approval. No connector can apply a remedy. Use trusted, pre-redacted, read-only inputs. The runtime guards and pattern filters have limits. See [the CPU profile](docs/CPU_V6.md), [input contract](docs/BUNDLE.md) and [class extension guide](docs/ADDING_A_CLASS.md).

## Evidence and scope

| Material | Interpretation |
|---|---|
| Clock example | A local Qwen run on a synthetic time-encoding incident. The [earlier laptop run](docs/SignalTrace_Level01_Live_Run.pdf) and the archived Linux run reached the same diagnosis. The agent rejected a misleading Git edit and changed its countercheck after an empty log search. |
| Four generated checks | Two cases with a diagnosable origin, a case where a proposed limit change does not explain a failure, and a healthy control. The numerical pair also tests instruction quarantine. Each is a scenario-specific acceptance check. |
| 30 regression packages in [deliverables/incidents](deliverables/incidents) | Earlier deterministic comparison outputs on development fixtures. Both fixture suites were inspected during development. |
| [Offline example](deliverables/planner-demo/report.html) | Eight recorded, manually supplied decisions with no live inference. This differs from the twelve-turn CPU run. |

No private FedEx telemetry, production access or judge-hidden incidents are included. These results do not estimate generalization accuracy. The original CLI, dashboard and comparison utilities use other planner interfaces. Use **run_ollama_cpu_v6.py** for this entry.

## Reproducing checks

```sh
python -X utf8 -m pytest -q
python -X utf8 eval/check_hardcoding.py
```

The automated suite includes simulated model decisions. To run a new batch with actual local inference, execute `python -X utf8 validate_round1.py --model qwen3:4b --seed 17421`. The evaluator creates a fresh directory below `out`. It generates label-free inputs, runs the CPU agent in a separate process and evaluates the exported outputs. The seed controls generation of test data. No sampling seed is sent to the model. Use the recorded seed from the assembled usage declaration to reproduce a different batch.

For a recorded walkthrough without inference, see [demo notes](docs/DEMO.md). See [dependencies and attribution](LICENSES.md) for runtime and development tools.
