# Level 01 live demonstration

## Start the live investigation

Use the CPU demo command from the README with the local server ready. The clock example took about 160 seconds for investigation plus about 18 seconds for startup on the reported laptop. Timing and action order can vary. The preflight checks JSON actions without incident data.

## Tell the story while it runs

**Signal.** A downstream report says departure totals have stopped moving. Run metadata places the first failing job at slot_assigner. Its upstream input comes from clock_ingress.

**Alternative explanation.** A Git change mentions the missing field. In the recorded run, the query for earlier failures turned up a preview error at 03:30 UTC. The Git change happened at 10:00 UTC. Show the earlier record that invalidates the tempting explanation.

**Replanning.** The upstream configuration switched from offset_aware to compact_local. A source observation connects compact_local to a missing fold_marker. An empty log search gives no independent support. The model asks for a different source, execution history. The earlier consumer run succeeded.

**Decision.** Two different instants became the same local time. The earlier success and the linked configuration, source sample and symptom support a likely trigger at clock_ingress. Explain the 0.75 score using page 2 of the design. No repair was executed.

## Show the proof

1. Open the fresh report and expand the evidence links and hypothesis outcomes. A different live result should be shown as observed.
2. In the archived twelve-turn example, L0010 is contradicted by L0007. L0012, L0011 and L0008 form the upstream path. L0003 supplies the earlier healthy comparison. Open the trace for action order and the ledger for exact rows.
3. Compare the two measured-width cases in the batch. One crosses the changed bound. The other stays inside. An inconclusive or proximate response on the latter avoids a false attribution. Point out the quarantined instruction and pending human approval.
4. Show the model choices in ollama_cpu.json. The controller restricted the available choices and checked proof. The wording is generated from selected fields.

## If the service is unavailable

Show the saved reports and identify them as previous runs. The optional offline command below revalidates an older eight-step demonstration with manually supplied decisions. It calls no model.

```sh
python -X utf8 -m agent.cli examples/clock --replay examples/clock-trace.json --out out/offline-example
```

## Verify the five archived investigations

From the project root, after setup, run `python -X utf8 verify_submission.py` in the virtual environment. This replays the saved V6 selections against freshly loaded inputs, without Ollama. It recreates each menu, checks the message and schema hashes and runs each selection through the regular controller. It then compares the rebuilt ledger records, trace, hypotheses and diagnosis to the live artifacts. Collection timestamps and live inference timings are specific to each execution.

This checks consistency and reproducibility of the saved decisions. It cannot authenticate a provider or guarantee identical future model choices. The historical offline example above uses a different trace.

[Read the one-minute pitch](PITCH.md) or [inspect the saved clock decision](../evidence/clock/package.md).
