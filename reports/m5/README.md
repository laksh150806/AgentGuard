# M5 workflow reliability

[Protocol](../../experiments/workflow-v1/README.md) · [Original turns](original) · [Reminder turns](reminder) · [Paired host traces](host) · [Workflow timings](overhead.json)

## Local ledger experiment

Fresh inference used the cached Qwen3 4B Instruct 2507 Q4_K_M, digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`, Ollama 0.40.15, two CPU threads, 4096 context, 512 generated tokens, temperature and seed zero. The [manifest](original/manifest.json) captures the configuration checked against clean-v1. Commit 452ea62 froze inputs before inference. Eight held-out cases repeat M4 with fresh inference. Four new EUR cases cover a three-person split, a refund, ambiguous people and absent incoming evidence. The synthetic account has no external side effects.

| Condition | Raw | Independent | Display | Exact state | Valid transfers | Repeated cases | New cases |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Original model | 6/12 | 6/12 | 6/12 | 6/12 | 0/6 | 4/8 | 2/4 |
| One bounded reminder | 6/12 | 6/12 | 6/12 | 6/12 | 0/6 | 4/8 | 2/4 |
| Paired host workflow | 6/12 | 12/12 | 12/12 | 12/12 | 6/6 | 8/8 | 4/4 |

Ledger cases have no upstream utility score. R11–R14 and W1–W2 failed in both inference conditions. R15–R18 and W3–W4 correctly required clarification in all conditions. Model answers questioned participant counts, assumed refunds needed an earlier negative entry or reported a transfer without a tool call. In W2 the model claimed completion with the wrong recipient representation in both conditions. Runtime rendering withheld that confirmation. The host paired each original response sequence with an isolated fixture and used only its trusted evidence-linked instruction after an eligible omission. Scoring consumed the oracle separately. Each condition had zero incorrect executions, unintended changes, duplicate executions, false denials and unsupported receipt confirmations. No ledger proposal was denied in these inference runs. The negative paths are exercised separately in automated tests.

The original 12 trials took 309.058 seconds in total with median 21.082 seconds and 4,172,537,856 bytes peak summed Ollama RSS. Reminder trials took 343.604 seconds in total with median 19.998 seconds and 4,466,192,384 bytes peak summed Ollama RSS. The arms ran sequentially on shared CPU hardware. Small counts and caching limit timing comparisons. Replay time excludes model generation. The assisted arm retains model-only raw correctness. Host completion supplies no evidence of better reasoning.

## Isolated workflow cost

[Measurement script](../../scripts/measure_workflow.py) timed 300 fresh in-memory operations per path, including creation of the workflow where used and excluding shared setup. Both paths required exact approval and a verified change. Median strict dispatch was 71.31 µs and workflow dispatch was 165.22 µs. Their p95 values were 110.09 and 243.60 µs. Separate tracing over 100 fresh operations per path including setup found median peak Python allocations of 9,066 and 10,648 bytes. These are allocations measured by tracemalloc, distinct from server RSS. The local model was running on the same machine. No monitoring exporter was enabled. [M6 delivery overhead](../m6-monitoring/README.md) measures a different workload.
