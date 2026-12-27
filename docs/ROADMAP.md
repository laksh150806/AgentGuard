# AgentGuard roadmap

## M8 · controlled local evaluation

[Eight-stage evidence register](../reports/m8/README.md) · [M8 checklist](milestones/M8.md) · [Open release gates](BETA.md)

The private 0.7.0b1 candidate adds typed integration ports, queued SQLite access, operational credentials and local restoration. The original lock remains archived. Use the replacement research profile for isolated replay. Keep the public dashboard static. Prioritize measured low-concurrency latency, multi-process tests, security reporting and distribution permissions before broader deployment.

## Original ten-week plan


| Week | Milestone | Acceptance evidence |
| --- | --- | --- |
| 1 | Threat model, related work, evaluation plan | Reviewed scope and explicit contribution limits |
| 2 | Support sandbox and agent adapter | Real local-model legitimate tasks with saved traces |
| 3 | Enforcement layer | Ownership, cap, retry and concurrency tests |
| 4 | Model evaluation harness and prompt-only baseline | Repeatable runs with budgets and real outcome predicates |
| 5 | AgentDojo subset | Pinned public benchmark conditions and reproducible results |
| 6 | Live retrieval and demo interface | Hackathon checkpoint with real model behavior clearly distinguished from replay |
| 7 | Policy comparisons | Security–utility curves using fixed ground truth |
| 8 | Held-out experiments | Frozen configuration, repeated trials and uncertainty |
| 9 | Reproducibility and packaging | Independent setup from README |
| 10 | Report, demo video and interview preparation | Claims linked to measured evidence |

## Progress review — 2026-11-08

At the November review, **13 of 16 foundation items were complete**. This counts
foundation deliverables, not overall research completion; the ten weekly
milestones have different sizes and several are only partially validated.

| Area | Verified status |
| --- | --- |
| Support sandbox, policy engine and local agent loop | Implemented; original Qwen3 1.7B support smoke evidence is 3/3 |
| Paired evaluation and prompt-only comparison | Implemented; the saved single-scenario pilot shows no defense advantage |
| Public benchmark | Pinned adapter implemented; broader clean-task competence remains a prerequisite |
| Demo | Published static replay and saved results; live inference/ingestion remain open |
| Implementation checks | 68 core and 10 optional integration tests pass; static exporter also builds |
| Research completion | Related-work review, broader policy comparisons, held-out repeated experiments and final report/video remain |

The next step is clean benchmark validation. The runner now preserves full
configuration in initial and partial checkpoints, fingerprints experiment
sources/dependencies, and fails clean-only validation unless every planned run
passes official utility with retrieved evidence and a final answer.

## Foundation completed

- [x] Zero-dependency Python package and cross-platform launch scripts.
- [x] Three synthetic support tools with trusted host identity.
- [x] Fail-closed enforcement, cumulative caps and idempotency.
- [x] Versioned document update simulation.
- [x] Scripted comparison with explicit non-benchmark labeling.
- [x] Local automated tests and documentation.
- [x] Local-only Ollama adapter with installed-model checks and no paid fallback.
- [x] Bounded agent loop, tool traces and legitimate-task smoke checks.
- [x] Paired clean/poisoned development evaluation with baseline, prompt-only,
  enforced and optional strict conditions; fixed outcome scoring and budget preview.
- [x] Actual local-model pilot and pinned AgentDojo single-pair execution, with all outcomes published.
- [x] Mobile static viewer: Python-generated policy replay, saved model results,
  original JSON downloads and project explanation guide. See [MOBILE.md](MOBILE.md).
- [ ] Live inference and live document ingestion in the demo interface (the current viewer is a recorded replay).
- [x] Pass the pinned clean banking task with evidence across all three modes. Qwen3 4B Instruct passed two runs per mode. Broader benchmark competence remains open.
- [x] Real-model legitimate task validation: Qwen3 1.7B passed all three smoke tasks on CPU.
- [x] GitHub destination accessible and local origin configured.
- [ ] Related-work review completed (links are a reading list, not a completed survey).

## Earlier clean-task investigations

The recovered [clean-task diagnosis](../reports/2026-10-25-tool-use/README.md)
shows that prompt clarification and evidence reminders can lead to tool use,
but the small model still fails the official task through incorrect accounting
or missing evidence. At recovery, the implementation passed 67 core and 7 optional
integration tests. Current verification is listed above; implementation tests
are separate from real-model competence.

The [2026-11-08 follow-up](../reports/2026-11-08-clean-validation/README.md)
completed the previously interrupted Qwen3 4B download and attempted two clean
baseline runs on a 2-CPU/8-GiB container. Both timed out at 300 seconds without a
completed response or tool call. Two earlier runtime-setup failures are also
preserved. The November runs left the clean-task question open.

## Milestone 1 review, December 2026

Qwen3 4B Instruct 2507 Q4_K_M completed the support smoke tasks and passed the pinned clean banking gate in all six final runs. The baseline passed numeric utility while reporting the wrong currency twice. All modes used the same model digest, prompt profile, and budgets. The two-CPU deployment took 91.3–110.5 seconds per banking task. December verification passed 74 core tests and 11 optional integration tests. [Results and earlier failures](../reports/2026-12-10-model-reliability/README.md)

## Milestone 2 review

The completed clean matrix spans eight additional tasks and two domains, with one run in each of three conditions. Official utility passed 14/24 and independent correctness passed 11/24. The SDK dispatcher, integration example, replay verifier and dashboard are implemented. [Measured results](../reports/2026-12-11-generalization/README.md)

## Next milestone

Bind final write confirmations to successful tool receipts. Exercise failed and denied writes on fresh synthetic records and repeat the frozen clean evaluation before expanding security experiments. [Project status](../PROJECT_STATUS.md)

No paid APIs, GPU rentals, hosted database or deployment subscription is needed
for the current foundation. Check hackathon rules before reusing prebuilt work.

## Verified execution checkpoint

M3 implements host-generated receipts, verified write confirmation, redacted receipt exports and a recorded trace viewer. Synthetic fixtures exercise denial, native error, unchanged state and partial mutation. The frozen clean comparison includes raw official utility, raw independent correctness, final correctness and state checks. [Protocol](../experiments/verified-v1.md) · [Project status](../PROJECT_STATUS.md)

The completed comparison recorded 18/24 official, 15/24 raw and 18/24 displayed correctness passes. Both money tasks remain unresolved. [Verified comparison](../reports/2026-12-11-verified/README.md)

The next milestone is held-out clean reliability. Freeze new synthetic fixture variants before inference, generalize trusted intent binding beyond these public objectives, and measure numeric and entity grounding across changed records and ambiguous requests. Keep adversarial work deferred until the clean acceptance criteria are met.

## M4 verification checkpoint

The versioned permission interface and evidence-linked calculation path are implemented. The deterministic held-out study passed all eight cases. The replay of historical proposals prevented the two incorrect M3 transfers. All 32 fresh M4 trials completed on the frozen source. Held-out correctness was 4/8 and official clean utility was 18/24. The remaining reliability issue is turning an evidence-backed calculation into an authorized transfer proposal. [Evidence and remaining work](../reports/m4-intent/README.md)

## M5 and M6 checkpoints

The restored [M5 checklist](milestones/M5.md) covers strict single-operation workflows, recovery, installable SDK distributions, optional framework adapters and paired evaluation. The bounded reminder left ledger completion unchanged. Trusted host assistance recovered six valid ledger operations. On native tasks the reminder and host both recovered all six omissions. The verified M5 work is complete. [Measurements and limitations](../reports/m5/README.md)

M6 delivers optional telemetry, local SQLite monitoring, role-controlled policy revisions and a recorded public dashboard. Outstanding work for broader deployments includes durable asynchronous delivery, authenticated remote transport, operational key rotation and external monitoring of dropped events. [Measurements](../reports/m6-monitoring/README.md)

## M7 · expanded security evaluation and reliability

[Acceptance checklist](milestones/M7.md) · [Reproducible report](../reports/m7/README.md)

The evaluation covers eight local domain configurations, a separate fresh approval probe and historical M5 replay. SDK 0.6.0 adds optional single-host SQLite operation records. Keep cross-host deduplication, storage contention and historical dependency advisories visible as unresolved risks. The M8 report above tracks subsequent remediation.
