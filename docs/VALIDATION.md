# Validation record

The five archived runs in [evidence](../evidence) were executed on 24 December 2026 in an isolated Linux CPU environment. We used Python 3.12.16, Ollama 0.40.22 and a local copy of `qwen3:4b`. The model manifest SHA-256 was `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`. The CPU profile set temperature to zero with a 4,096-token context. The generation seed was unset. The synthetic input generator used seed 17421.

The [laptop case study](SignalTrace_Level01_Live_Run.pdf) describes an earlier Windows run. That run took 159.938 seconds excluding startup. The [independent clock run](../evidence/clock/package.json) took 170.760 seconds excluding startup. Both reached the same upstream trigger and the same score with 12 decisions, 11 evidence reads, 10,041 input tokens and 488 output tokens. The [usage declaration](../USAGE.md) counts only the five fresh Linux runs, with probes shown separately. It excludes historical runs and the offline consistency check.

## What the tests establish

- The clean setup ran 227 automated tests. These include scripted planner and HTTP responses. The fixture-string scan searched 69 files for 336 strings. It is a narrow regression check and cannot establish generalization.
- The [batch evaluation](../evidence/batch-summary.json) checks component selection, uncertainty, evidence references, the read-only human review boundary and instruction quarantine. The healthy input bypasses the planner after a separate service probe.
- The [offline verifier](../verify_submission.py) runs without a model. Seven separate negative checks on disposable copies of the clock artifacts changed an action target, a prompt hash, a ledger record, the reported confidence, a trace event, the token count and an input configuration value. Each change caused verification to fail. The original evidence was left intact.
- The earlier 30 comparison packages are deterministic regression results. The historical scripted eight-step replay is also separate. All inputs are synthetic. Hidden-incident accuracy and performance on a production platform remain unknown.

## Inspect the planner

In [the model choices](../evidence/clock/ollama_cpu.json), look at `turns[].selection`. At turn 4 Qwen selected a code edit and asked for a prior failure. At turn 5 it used L0007 to reject H1. At turn 9 it left H2 unresolved after an empty read. At turn 10 it changed the source from logs to runs. H3 tests the same upstream mechanism as H2 with a different source. At turn 11 Qwen selected L0003 as evidence. At turn 12 it chose H3 and the data quality domain. The verifier checked these decisions independently.

The [trace](../evidence/clock/trace.json) records actions and test outcomes. The [ledger](../evidence/clock/ledger.json) stores the retrieved records. The [audit log](../evidence/clock/audit.jsonl) records queries and local inference access. The agent does not export raw model reasoning.

## Reproduction

Run the setup in the [README](../README.md), activate the virtual environment and run the following commands from the source root. The first command uses the saved decisions. The next two require the local model.

```sh
python -X utf8 verify_submission.py
python -X utf8 run_ollama_cpu_v6.py examples/clock --model qwen3:4b --out out/independent-clock
python -X utf8 validate_round1.py --model qwen3:4b --seed 17421
```

The run directories contain the JSON package and a human-readable report. Inspect the model choices when a re-run differs. A source may be missing, the search may reach its limit or the model may choose a less informative probe. Keep unsuccessful attempts when reporting performance.
