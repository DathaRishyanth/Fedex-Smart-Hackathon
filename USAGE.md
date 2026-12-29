# SignalTrace | Level 02 usage declaration

The [run ledger](results/usage.json) contains per-incident counts and elapsed investigation times. The table counts one delivered batch. Development, repeated verification, setup and unit tests are separate.

| Mode | Cases | Evidence reads | New model calls | New tokens |
|---|---:|---:|---:|---:|
| Recorded Qwen selectors with fresh reads | 5 | 36 | 0 | 0 |
| Deterministic baseline | 30 | 254 | 0 | 0 |
| Total | 35 | 290 | 0 | 0 |

The replay used 31 previously recorded planner choices. It recomputed the checks, diagnosis, recommendation and review package. The recommendation policy and HTML review use no model or external service. The stored 0.88 s total is the sum of rounded in-process investigation timers. It excludes setup, rendering, file output and the historical model runtime. No new live Qwen run was made for this release.

For live inference the CPU runner targets local Ollama on loopback. Each run writes its investigation usage in package.json and records preflight, server version and individual choices in ollama_cpu.json. Record the installed model digest separately. The profile sets a 4,096-token context, 7,200-byte state, 180-second per-request limit, 900-second investigation limit, 40 steps, 14 model turns and a 90,000-token investigation budget. Validate local model licensing and service configuration before using confidential data.

## Archived local inference from Level 01

This table covers one clock example and four synthetic checks. Each execution includes a separate startup probe. The healthy control uses zero investigation turns. Times are measured in seconds.

| Run | Model | Ollama | Calls | Tool reads | Input | Output | Seconds | Denied |
|---|---|---|---:|---:|---:|---:|---:|---:|
| clock | qwen3:4b | 0.40.22 | 12 | 11 | 10041 | 488 | 170.760 | 0 |
| case1 | qwen3:4b | 0.40.22 | 7 | 8 | 4700 | 262 | 85.766 | 0 |
| case2 | qwen3:4b | 0.40.22 | 5 | 6 | 3321 | 189 | 47.564 | 0 |
| case3 | qwen3:4b | 0.40.22 | 0 | 3 | 0 | 0 | 0.003 | 0 |
| case4 | qwen3:4b | 0.40.22 | 7 | 8 | 4382 | 261 | 70.237 | 0 |
| **Investigations** | | | 31 | 36 | 22444 | 1200 | 374.330 | 0 |

The five startup probes consumed 200 input and 210 output tokens in 34.85 seconds. Combined usage was 36 model calls and 24054 tokens. A missing count is shown as None. USAGE.json separates the phases per run.

## Reproduction

- Synthetic data seed 17421. V6 sends temperature zero and no sampling seed.
- Each live run used a local Ollama endpoint. No hosted inference or external incident service was used. The model weights, Ollama and Python dependencies are provisioned separately.
- The CPU instructions, choice schema and rendering code are in run_ollama_cpu_v6.py. The per-run diagnostics record prompt and instruction hashes, accepted selectors and token counts.
- Runner SHA-256 `a313c61250ad2b72226d1b7219d75852496955c4125210b28bbe032b513e6672`.
- Development assistance, installation and previous debugging attempts are outside these measurements.

The four generated checks are acceptance tests. Their pass count is not a hidden-set accuracy estimate.
