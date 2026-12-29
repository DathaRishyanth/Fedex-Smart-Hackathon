# SignalTrace | Live demonstration

Use Python 3.12 and run setup from the [README](../README.md) in advance. Keep a copy of the extracted results available offline. Never demonstrate on unapproved data.

## Before presenting

1. Start Ollama locally and check that `ollama list` contains `qwen3:4b`. Test the structured response with `python -X utf8 run_ollama_cpu_v6.py --probe-only --model qwen3:4b`. A failed probe sends no incident.
2. Launch `python -X utf8 demo.py --model qwen3:4b`. The simulator writes timestamped synthetic records to its own temporary SQLite database. The investigator opens the finished snapshot read-only. Model latency varies. The earlier clock investigation took about 171 seconds plus startup.
3. If local inference is unavailable, run `python -X utf8 demo.py` and explicitly describe the saved Qwen choices. This still generates a fresh database, performs fresh reads and calculates a new recommendation. The report identifies the run as a replay. For a new input without a model, use the baseline command in the README.

## Four-minute walkthrough

| Time | Show | Explain |
|---|---|---|
| 0:00–0:40 | Terminal and the clock summary | The report is stale. A high-criticality job missed its deadline. The first failure and the origin are on different components. |
| 0:40–1:30 | Hypotheses and counterevidence | In the recorded example, a 03:30 error predates the 10:00 logging edit. That rules the edit out as the initiating event. A search without results proves nothing. |
| 1:30–2:20 | Evidence links L0012, L0011, L0008 and L0003 in the saved clock report | One earlier setting change, two distinct instants encoded as the same local time, a failing consumer and an earlier successful run support a 0.75 score. Fresh runs may choose different evidence. |
| 2:20–3:00 | Risk, validation and rollback | Check the active setting first. In isolation, replay both repeated local times and an ordinary time. Require two distinct instants, correct departure totals and no duplicates. Discard a failed candidate and preserve the original snapshot. |
| 3:00–3:35 | Compare case1 and case2 from results/index.html | At 64 bytes both limits admit the frame. At 76 bytes only the old 110-byte limit admits it. Both reports flag the instruction hidden in a log. |
| 3:35–4:00 | Human decision | Choose Request more investigation and a reason on a demo report. Download the receipt and verify it with the matching folder. The investigation stops. Nothing is applied. |

## If judges provide a bundle

Use the live command with the supplied directory or compatible SQLite file and a fresh output path. Check the input contract before running. Open the resulting report, show the cited evidence and share the entire output directory through the agreed evaluation channel. Never substitute a saved replay for a new evaluation. Keep sensitive judge inputs and outputs off the public repository.
