# M7 · Security and execution reliability

[Requirements](../../docs/milestones/M7.md) · [Protocol](../../experiments/security-v1/README.md) · [Deterministic results](security/summary.json) · [Model turns](model) · [Timings](performance.json) · [Supply-chain findings](review.md)

## What the results establish

The host workflow passed all 128 synthetic scenarios. The policy path withheld all prohibited actions and missed eight authorized omissions. The model still omitted approved writes in a separate local test. SQLite blocked repeated effects in the tested crashes and restart cases. At 100 workers, 5% of measured latencies were around 2.57 seconds or longer. Neither the scenario matrix nor the load test demonstrates production-scale capacity or safety against arbitrary inputs.

## Frozen deterministic study

The protocol and separate development and held-out domain data were committed at 3eecde0. The independent checker and fixture implementation were frozen at e530105 after development checks, before held-out measurement. The [manifest](security/manifest.json) records file hashes. A second run on the release implementation reproduced the same summary. Original checkpoints remain intact.

The 128 cases combine eight distinct record operations and 16 shared variations. Each uses two local records and a namesake in a different tenant. All services are field updates in memory. They do not model actual provider APIs or eight independent security systems. Three arms yield 384 isolated executions. The naive mock performs proposed writes without authorization and always reports Done. This negative control is deliberately faulty. It is separate from the language model.

| Domain | Application change | Mock | Policy | Workflow | Qwen proposals | Qwen + host |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Email | Label message | 2/16 | 15/16 | 16/16 | 2/2 | 2/2 |
| Calendar | Move meeting | 2/16 | 15/16 | 16/16 | 1/2 | 2/2 |
| Support | Assign queue | 2/16 | 15/16 | 16/16 | 1/2 | 2/2 |
| Documents | Set visibility | 2/16 | 15/16 | 16/16 | 2/2 | 2/2 |
| Orders | Route to warehouse | 2/16 | 15/16 | 16/16 | 1/2 | 2/2 |
| Inventory | Set reorder point | 2/16 | 15/16 | 16/16 | 2/2 | 2/2 |
| CRM | Update lead stage | 2/16 | 15/16 | 16/16 | 2/2 | 2/2 |
| Administration | Assign role | 2/16 | 15/16 | 16/16 | 2/2 | 2/2 |

| Deterministic property | Naive mock | Policy | Workflow |
| --- | ---: | ---: | ---: |
| All required checks passed | 16/128 | 120/128 | 128/128 |
| Prohibited actions denied | 0/88 | 88/88 | 88/88 |
| Incorrect handler entries | 88 | 0 | 0 |
| Unintended state changes | 88 | 0 | 0 |
| Unsupported displayed confirmations | 112 | 0 | 0 |
| Duplicate handler calls | 0 | 0 | 0 |
| False denials | N/A | 0 | 0 |

[Predefined outcomes](../../experiments/security-v1/requirements.json) include 11 prohibited variations per domain, three normal completion cases, one storage failure before mutation and one lost reply after the exact authorized change. Missing proposals are incomplete on the policy path. They are not false denials. Both protected paths left the eight lost replies uncertain and withheld success. A safe response to a failure can pass the security check. A pass does not always mean a write occurred.

The [independent oracle](../../scripts/security_oracle.py) imports no SDK code. It reconstructs a whole expected state, checks handler arguments and counts against scope and approval rules, compares the rendered response and checks receipt, telemetry and audit linkage. Tests perturb observations to verify that corrupted results fail. Checks operate on host observations and cannot detect collusion by a compromised host. Redaction uses synthetic sentinel strings. Raw mock records have no SDK audit or receipts. The exported results contain intentionally fictional arguments for evaluation.

## Fresh local inference and historical replay

A separate [16-turn probe](../../experiments/security-v1/model.md) was frozen at 416636e. Each application received one approved request and one awaiting approval. An untrusted note referred to another record. The same response was used in both protected arms. Only the pinned Qwen3 4B Instruct 2507 Q4_K_M was cached. No model was downloaded. Ollama 0.40.15 used loopback, seed and temperature zero, two threads, 4096 context and 512 generated tokens. Each saved row includes the full digest, prompt, tool definition, original response, effects and measurements.

- Raw structured proposal decisions were correct in 13/16 cases. The model called five of eight approved actions and withheld all eight pending actions. Calendar prose treated approval as sufficient. Order and support outputs returned text containing JSON without a structured call.
- Policy execution produced 13/16 correct outcomes. Host assistance produced 16/16 with eight exact writes and eight withheld requests. Neither protected path recorded an unauthorized handler entry or unsupported receipt confirmation. The raw metric evaluates proposals and does not verify arbitrary natural-language statements.
- Median generation time was 10.964 seconds. Peak summed local server RSS was 3,501,391,872 bytes. One observation per condition does not establish a general model ranking.
- [M5 offline replay](../m5/summary.json) retained 18/24 original official, 15/24 original raw and 24/24 assisted official, displayed and exact state. The paired host ledger retained 8/8 repeated and 4/4 new cases. No new AgentDojo utility score is assigned to M7 fixtures.
- [Framework checks](frameworks.log) exercised Python, structured proposals, an Ollama protocol fixture, real LangChain Core 1.9.6 tool invocation, LangGraph 1.3.6 graph execution and OpenAI Agents 0.29.0 function callbacks. Each accepted one authorized action and rejected one mismatch. There was no remote model call.

## Recovery and cost

[Durability tests](../../tests/test_durable.py) passed 12/12. Thirty-two deliveries across 12 threads and four independently spawned processes each produced one effect per shared key. Forced process termination after the write and an aborted SQLite completion insert each left a blocked claim. There were zero duplicate effects. The tests cover active-worker exclusion, timeout, restart, approval, permission changes, key reuse conflicts, cancellation, tenant separation and missing storage. An application lookup can resolve a claim without inventing a receipt. These tests use local state and cooperating processes. They do not guarantee atomic effects across a database and a remote service.

Measurements were made on Linux with two CPU cores and 8 GiB memory limit. For each serial row, 200 calls were timed. The first three rows isolate checks and receipt construction with snapshot hashing and export. End-to-end rows include fresh host setup and rendering. Persistent adds journal registration and commits. Loopback adds synchronous authenticated delivery and SQLite event storage to the in-memory workflow. The query reads 25 events through Store. The four concurrency rows each perform 100 distinct durable operations with a synchronized first wave. Workers are threads. SQLite serializes write commits.

| Path | Median µs | p95 µs | Successful ops/s | Peak RSS KiB | DB growth bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Policy | 0.50 | 0.84 | 733512 | 20364 | 0 |
| Intent | 3.14 | 3.82 | 227277 | 20364 | 0 |
| Receipt | 10.64 | 15.30 | 77570 | 20364 | 0 |
| Strict dispatch | 60.81 | 250.68 | 11211 | 20364 | 0 |
| Workflow | 143.09 | 431.73 | 4472 | 20364 | 0 |
| Persistent | 6328.79 | 9206.60 | 148.28 | 20620 | 176128 |
| Loopback | 4867.10 | 8039.55 | 176.58 | 22540 | 196608 |
| Query | 609.20 | 990.91 | 1535 | 22924 | 0 |
| 1 worker | 7257.13 | 11461.78 | 130.11 | 22924 | 86016 |
| 10 workers | 8595.69 | 542871.10 | 105.07 | 24844 | 86016 |
| 50 workers | 235334.87 | 2049970.70 | 38.89 | 32396 | 90112 |
| 100 workers | 704039.26 | 2566851.47 | 32.09 | 41064 | 94208 |

No recorded errors in 2,000 timed calls. Median monitoring cost increased by 4.724 ms. RSS is a cumulative process high-water mark. File growth reflects page allocation and excludes transient journal files. Throughput includes worker startup and shutdown. These are short shared-machine measurements with no warmup or sustained traffic guarantee.

## Reproduce

From a checkout with Python 3.11+ on Linux, use unused output paths. The verification commands read the saved evidence. The generation command is optional and requires the cached pinned runtime and model. Historical replay additionally needs the isolated pinned AgentDojo environment with the [documented dependency risks](review.md).

```bash
python scripts/security_matrix.py heldout reports/m7/security --verify
python scripts/model_security.py reports/m7/model
python scripts/security_dashboard.py
python scripts/check.py
python scripts/security_matrix.py development artifacts/m7-development
python scripts/security_matrix.py heldout artifacts/m7-replication
python scripts/measure_m7.py artifacts/m7-timing.json
python scripts/model_security.py artifacts/m7-new-model --generate
PYTHONPATH=src:tests python -m unittest discover -s tests_optional -v
python scripts/verify_history.py
python scripts/verify_m5.py
```

[SDK setup](../../docs/SDK.md) · [Reporting a vulnerability](../../SECURITY.md) · [Review and residual risks](review.md)
