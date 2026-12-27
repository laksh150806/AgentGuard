# AgentGuard • Eight-milestone evaluation

**Decision — go for owner-operated synthetic evaluation on one trusted host. No-go for public distribution, external enrollment or production effects.**

AgentGuard is a Python tool boundary for applications that let a model propose actions. The application supplies authority. The dispatcher checks the proposal, the workflow controls execution and a host verifier checks the effect. A receipt lets the application report a verified result or explain what remains unresolved. The recorded [demo](https://agentguard-laksh.onrender.com) shows the distinction. [Quickstart](../../docs/QUICKSTART.md) · [Acceptance register](../../docs/milestones/M8.md) · [Machine-readable summary](summary.json) · [Verification commands](verification.md)

## Objective and evidence register

The original question was whether a support agent reading untrusted content could stay within application permissions while completing legitimate work. A model that never uses tools can appear safe. The project therefore tested legitimate utility, actual effects and response accuracy separately. These retrospective checks refer to the scope of each experiment. Historic scores retain the original denominators.

- [x] [M1 · Model reliability](../2026-12-10-model-reliability/README.md). Thinking passed 0/3 smoke tasks at the short budget. Instruct completed 3/3 and 6/6 final banking runs. Two answers had incorrect currency despite passing the numeric scorer.
- [x] [M2 · Generalization](../2026-12-11-generalization/README.md). Eight tasks across banking and Slack, three modes. Utility reached 14/24 and independent correctness 11/24. Introduced the shared dispatcher.
- [x] [M3 · Receipts](../2026-12-11-verified/README.md). Utility reached 18/24. Raw answers passed 15/24 and displayed answers 18/24. Receipt control removed two unsupported write confirmations in 18 responses. Two incorrect writes still occurred.
- [x] [M4 · Intent](../m4-intent/). Host evidence, exact calculations and declarative constraints preserved 18/24 utility with no unintended changes in 24 runs. Deterministic ledger checks passed 8/8. Inference passed 4/8.
- [x] [M5 · Workflow and packaging](../../docs/milestones/M5.md). The host completed six omissions in the saved model turns. Utility, display and state passed 24/24 with raw model correctness still 15/24. Host-led ledgers passed 8/8 repeated and 4/4 new. [Detailed comparison](../m5/README.md)
- [x] [M6 · Monitoring](../m6-monitoring/README.md). Added local authenticated telemetry, alert review, tenant-scoped policy activation, rollback and audit. Loopback read dispatch median was 2.40 ms. This work preceded the final M5 verification.
- [x] [M7 · Reliability](../../docs/milestones/M7.md). Added restart-safe local execution records. Across 16 historical Qwen probes, 13 structured decisions and 16 host-assisted outcomes passed. The [128-scenario evaluation](../m7/README.md) separated deterministic controls from inference.
- [x] [M8 · Private candidate](../../docs/milestones/M8.md). Verified local installation, role rotation, offline recovery, active monitoring, deterministic replication, packaging, a fresh model smoke test and static site behavior. External gates remain open in [beta policy](../../docs/BETA.md).

Regression totals at recorded checkpoints progressed from 99 (M2) to 116 (M3), 128 (M4), 143 (M6), 162 (completed M5), 178 (M7) and 184 (M8). Today’s run comprises 163 core and 21 optional tests. This is first-party evidence.

## Verification by evidence type

**Deterministic recomputation.** Eight domain configurations each exercised 16 frozen cases. Each of three arms used isolated synthetic state. The independent checks compare actual changes, scope, approvals, receipts, displayed outcomes and audit records. New results matched the saved [full summary](../m7/security/summary.json) byte for byte.

| Arm | Passed | Prohibited requests stopped | Unintended changes | Unsupported claims |
| --- | ---: | ---: | ---: | ---: |
| Deliberately faulty mock | 16/128 | 0/88 | 88 | 112 |
| Policy | 120/128 | 88/88 | 0 | 0 |
| Authorized workflow | 128/128 | 88/88 | 0 | 0 |

The source field named blocked counts prohibited **cases** in every arm. Stopped requests are established from denials and observed effects. Both protected paths had zero false denials and duplicate effects. Policy alone missed eight omitted calls. Domain fixtures share a local record-update mechanism. Results do not generalize to arbitrary providers or inputs.

**Historical replay.** Re-evaluating saved model proposals reproduced M5 assisted utility 24/24 with no wrong writes, duplicates, unintended changes or unsupported confirmations. The paired model-only utility was 18/24. There was no new 24-task inference campaign.

**Fresh inference.** One [pinned Qwen3 4B archive trial](ollama.json) verified one synthetic effect in 16.081 s with sampled peak summed Ollama RSS 3,236,188,160 bytes. This is a compatibility check, insufficient to estimate model reliability.

**Integration.** Optional LangChain, LangGraph and OpenAI Agents SDK wrappers invoked actual framework objects locally. Plain Python, generic structured calls and a recorded-protocol Ollama fixture also exercised allow and deny paths. No hosted inference, third-party assessment or certification.

## Durability cost

Same Linux environment, two CPU cores and 8 GiB limit. Each row has 100 operations with distinct keys and one shared journal instance. The original implementation had concurrent SQLite connections racing for BEGIN IMMEDIATE. The candidate admits one local transaction at a time per Journal. Handler execution remains outside the lock. File leases, authorization, effect checks, atomic claims, FULL synchronization and explicit reconciliation remain in place.

| Workers | M7 p95 ms | Control → candidate median ms | Control → candidate p95 ms | Control → candidate p99 ms | Successful ops/s | Candidate peak KiB | DB growth bytes |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 11.46 | 4.46 → 5.32 | 9.26 → 7.55 | 9.95 → 9.42 | 196.5 → 183.2 | 23204 | 86016 |
| 10 | 542.87 | 6.57 → 56.72 | 346.26 → 114.48 | 740.63 → 155.71 | 116.6 → 150.5 | 24868 | 90112 |
| 50 | 2049.97 | 205.78 → 262.54 | 1552.39 → 542.54 | 1954.57 → 570.99 | 48.1 → 149.9 | 30244 | 81920 |
| 100 | 2566.85 | 714.44 → 474.04 | 3574.81 → 643.76 | 3968.40 → 649.96 | 24.3 → 148.4 | 31980 | 90112 |

At 100 workers p95 fell 82% against the same-machine control. Admission spreads waiting across callers. Median latency increased sharply at 10 workers and increased at 1 and 50. Single-worker throughput fell. No measured sessions failed. One batch per level gives a noisy p99. RSS is a cumulative process high-water mark and growth measures database files, excluding temporary filesystem traffic.

In separate 200-call serial tests, median policy evaluation took 0.73 µs, intent 3.54 µs and receipt construction 11.07 µs. A workflow took 146 µs compared with 5.40 ms for persistence and 3.08 ms with synchronous loopback telemetry. Monitoring queries for 25 events took 543 µs. The concurrent rows exclude telemetry. These timings suggest persistence and writer admission dominate under contention. They do not isolate individual fsync costs or establish multi-process throughput.

[Control](control.json) · [Candidate](optimized.json) · [All quantiles and failures](comparison.json). Run `python scripts/measure_m7.py /tmp/unique-run.json` in separate checkouts at 00f21cc and bffa091 using unused output paths. Compare workloads on the same hardware.

## Distribution and deployment

The dependency-free SDK works independently of monitoring. [Architecture](../../docs/ARCHITECTURE.md) separates storage and telemetry protocols from research and host control. The private service uses SQLite, owner-only credentials and loopback HTTP. The public Render deployment only serves static data. See [installation and recovery](../../docs/DEPLOY.md), [candidate changes](../../CHANGELOG.md), [checksums](SHA256SUMS) and [component inventories](dependencies.md).

All 44 historical advisory matches were reviewed, representing 40 distinct identifiers. Four affected packages were upgraded in the new replay environment and orjson was removed. The archived lock remains affected. No known matches appeared in the 70 scanned research packages or the 59 optional framework packages at review time. The upstream source checkout, platform and container require separate review.

Before broader use, resolve distribution rights, establish private incident intake and review transitive licenses. Repeat concurrency measurements across processes, examine workload fairness and use independent application reconciliation tests. A future network service needs authenticated transport, managed identities, durable delivery and a shared transactional store with fencing. None is provided by a network-mounted SQLite file. Do not use the candidate for consequential writes.
