# SignalTrace in one minute

Departure totals stop updating. The reporting job has failed, but an upstream job still shows green. Where should the on-call engineer look first?

SignalTrace follows the pipeline back to the first failed job. A local Qwen model then chooses what to read and what would disprove each explanation. In this example, the latest code edit mentions the missing field. An earlier log shows the same error six and a half hours before the edit, so the agent rejects that lead.

It looks upstream. A setting changed how the system encoded time. Two different events now look like 01:30. The first log search comes back empty, so the model checks run history and finds a successful run before the change.

The verifier scores that explanation at 0.75. Every claim links to a record. If the evidence falls short, the agent says what is missing. The engineer gets the diagnosis and retains control of every change.

[Open the presentation](SignalTrace_Level01_Pitch.pdf) or [follow the demonstration](DEMO.md).
