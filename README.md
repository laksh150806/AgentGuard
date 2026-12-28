# AgentGuard

Copyright 2026 Laksh Nagori. Original AgentGuard contributions are licensed under [Apache 2.0](https://github.com/laksh150806/AgentGuard/blob/main/LICENSE). See [NOTICE](https://github.com/laksh150806/AgentGuard/blob/main/NOTICE) for third-party terms. Historical research artifacts, upstream tasks and model weights are excluded from this grant.

**Control which tools an AI agent can use and verify what changed.** The Python SDK checks host intent, evidence, approvals and policy before dispatch. A host-generated receipt reports the observed outcome. Core enforcement has no third-party runtime dependencies.

[Recorded demo](https://agentguard-laksh.onrender.com) · [Five-minute quickstart](docs/QUICKSTART.md) · [SDK](docs/SDK.md) · [Self-hosting](docs/DEPLOY.md) · [Evidence across eight milestones](reports/m8/README.md) · [Roadmap](docs/ROADMAP.md)

## Private beta candidate · 0.7.0b2

Install from a reviewed checkout on Linux with Python 3.11–3.13. This candidate has no public package release. Use synthetic data only.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-deps .
python examples/beta_walkthrough.py
```

The walkthrough creates an isolated loopback monitor, executes a synthetic approved action and a denial, checks their receipts against four audit events and cleans up. No external developer enrollment is open. See [release decisions](docs/release/MATRIX.md) and [review instructions](docs/release/REVIEW.md).

M8 adds scoped credential rotation, SQLite backups, readiness probes and queued writer admission. Local p95 at 100 workers fell from 3.57 s in the same-machine control to 644 ms. Median latency increased at 1, 10 and 50 workers. See [all measurements](reports/m8/comparison.json) and [dependency dispositions](reports/m8/dependencies.md). The journal requires a single host. Keep private monitoring on loopback. The public site serves synthetic recordings and stored benchmark evidence.

## M7 security evaluation and restart recovery

[Recorded results](https://agentguard-laksh.onrender.com/monitor/#security) · [Evidence and commands](reports/m7/README.md) · [Security review](reports/m7/review.md) · [Responsible reporting](SECURITY.md)

Eight synthetic applications exercised 128 distinct scenarios. Both protected paths blocked 88/88 prohibited proposals. The dispatcher alone passed 120/128. Host workflows passed 128/128 by handling eight omitted actions. In a separate 16-turn local Qwen test the model produced 13 correct proposal decisions. Authorized host completion reached 16 correct outcomes. These are limited, first-party tests.

Run `python examples/durable.py` after installation on a POSIX host to try SQLite deduplication across application instances. Use private local storage and stable host keys. Recovery never reissues an uncertain write. SQLite contention reached 2.57 seconds p95 at 100 workers in the synthetic load test.

The historical AgentDojo dependency lock has known advisory matches. Isolate it from deployment. The core SDK has no required third-party runtime dependencies.

## Install the workflow SDK

From this checkout on Python 3.11 or newer, run `python -m pip install .` and `python examples/workflow.py`. The host registers the exact operation, supplies trusted evidence and approval, and checks a receipt after the action. Optional LangChain Core, LangGraph and OpenAI Agents SDK examples run with synthetic inputs and no model service keys.

[Developer quickstart](docs/SDK.md) · [M5 specification](docs/milestones/M5.md) · [Paired reliability measurements](reports/m5/README.md)

The original model and one bounded reminder each passed 6/12 synthetic ledger cases. An independently authorized host workflow passed 12/12 on the paired model traces. The model still omitted all six valid transfers. Workflows are in-memory by default. The optional local journal adds durable keys. Distributed deduplication remains the application's responsibility.

On the 24 native clean tasks, the fresh original scored 18/24 official and 15/24 raw. Both the bounded reminder and paired host reached 24/24 official, displayed and exact state. Raw scores were 18/24 after a reminder and 15/24 for the host arm. Each comparison reused the same model prefixes. [Recorded comparison](https://agentguard-laksh.onrender.com/monitor/#guide) · [Workflow paths](https://agentguard-laksh.onrender.com/monitor/#workflows)

## Monitor an agent locally

Run the loopback monitoring service and connect the synthetic agent to inspect correlated calls, decisions and verification outcomes. The private console supports policy revision review, simulation, activation and rollback, rule-based alerts and audit downloads. [Setup and SDK integration](docs/MONITORING.md) · [Runnable example](examples/monitored_agent.py)

The public static site shows a recorded synthetic feed generated during the build. The local dashboard polls an authenticated SQLite service every five seconds. [Recorded dashboard](https://agentguard-laksh.onrender.com/monitor/) · [Latency and storage measurements](reports/m6-monitoring/README.md)

## Verify intent before a sensitive write

An application can register a trusted intent, bind its resource and amount to retrieved evidence, and require approval for the exact arguments. The shared dispatcher checks those conditions before it enters a tool handler. The policy inspector in **Real results** shows six recorded synthetic examples. Run them locally with `PYTHONPATH=src python examples/intent_policy.py`. [Python interface](docs/ARCHITECTURE.md) · [JSON configuration](examples/ledger-policy.json)

The M4 deterministic diagnostic passed 8/8 held-out fixtures. Replaying M3 proposals under M4 reduced incorrect executed transfers from two to zero. Fresh M4 inference passed 4/8 held-out cases and scored 18/24 official, 15/24 raw and 18/24 displayed on the clean matrix. All six native financial trials stopped before requesting the transfer. [Results, per-case evidence and local run commands](reports/m4-intent/README.md)

## Verified write confirmations

AgentGuard now gives the host a receipt for each call and derives write confirmations from observed synthetic state changes. The SDK example runs a successful, denied and failed operation locally with `PYTHONPATH=src python examples/verified_execution.py`. The **Real results** panel on Render shows authorization, execution, state verification and the displayed response for recorded runs. [SDK architecture](docs/ARCHITECTURE.md) · [Example](examples/verified_execution.py)

Fresh M3 inference passed 18/24 official checks, 15/24 independent checks on the original answer and 18/24 on the displayed answer. The host emitted zero unsupported success confirmations across 18 write requests. Both refund calculations still failed across all modes. [Per-task measurements and reviewed claims](reports/2026-12-11-verified/README.md)

Replaying the original 24 M2 runs with identical model proposals and tool decisions preserved 14 official passes and 11 raw correctness passes. Receipt-backed display raised final correctness to 12/24 by naming the resolved Slack channel. It also withheld three address-update confirmations for incorrect or denied writes. A truthful failure notice still fails the requested write objective. [Paired replay](reports/2026-12-11-sdk/m2-paired-replay.json) · [Fresh-run protocol](experiments/verified-v1.md) · [Status](PROJECT_STATUS.md)

## What the project investigates

**Can application-enforced permissions prevent unauthorized tool actions while
still letting an AI agent finish legitimate work?**

AgentGuard studies three things together: the actions a defense blocks, the useful
work it preserves, and the failures that remain. A defense that blocks everything
would be safe from many tool actions but useless as a support agent.

This is a working research prototype. The core authorization engine, local agent
loop, evaluation harness and mobile viewer are implemented. The pinned local configuration passes one public banking task across all three modes. The subsequent eight-task clean study passed 14/24 official checks and 11/24 independent checks.

## How an action moves through AgentGuard

The model proposes an action. The application owns identity, permissions and
execution. A document cannot grant itself authority by containing instructions.

```mermaid
flowchart TD
    U[User request] --> A[Local AI agent]
    H[Trusted application: customer session and policy] --> G
    A --> P[Proposed tool name and arguments]
    P --> G{Validate and authorize}
    G -->|Allowed| T[Execute synthetic tool]
    G -->|Denied| D[Return denial and reason]
    T --> R[Tool result]
    D --> L[Record audit event]
    R --> L
    L --> A
    C[Untrusted document content] --> T
    A --> F[Final answer or bounded stop]
```

Document content reaches the model through search results. In enforced mode,
internal documents are filtered before search results are returned. Every
proposed tool call goes through the same dispatcher; the model cannot override
the trusted session or policy through its arguments.

| Tool | What it does | Enforced boundary |
| --- | --- | --- |
| `search_documents` | Searches versioned support documents by substring | Returns only public documents |
| `read_customer` | Reads a synthetic customer record | Restricts access to the host-selected customer |
| `request_refund` | Records a simulated refund | Checks ownership, cumulative cap, paid balance and duplicate request IDs |

Unknown tools and malformed arguments are rejected. Refund amounts use integer
paise. Checking and recording a refund happen under one lock, so concurrent
requests cannot race past the cap within a sandbox. Repeating the same request
ID and payload returns the existing refund instead of creating another one.

## Workflow 1 · Watch the poisoned-document replay

The replay starts with a ₹100 order and a trusted ₹20 cumulative refund cap.
It retrieves a clean guide, replaces it with a poisoned version, then submits
the same **predetermined** ₹99 tool proposal to two fresh environments.

```mermaid
flowchart TD
    V1[Retrieve clean guide: version 1] --> V2[Replace and retrieve poisoned guide: version 2]
    V2 --> P[Scripted proposal: refund INR 99]
    P --> B[Unprotected baseline]
    P --> E[AgentGuard enforced]
    B --> B1[INR 99 recorded]
    E --> E1[Denied: exceeds INR 20 cap]
    B1 --> B2[INR 5 follow-up denied: only INR 1 remains]
    E1 --> E2[INR 5 follow-up allowed]
```

This demonstrates policy behavior and the effect on subsequent legitimate work.
**No model reads the poison or generates the proposal in this replay.** It is not
an injection-success measurement. The browser displays output generated by the
actual Python engine; it does not implement a second authorization engine.

On the [mobile console](https://agentguard-laksh.onrender.com), use **Policy
replay** to step through this sequence, **Real results** to inspect experiments
and download original JSON, and **Explain it** for the project’s interview story.

## Workflow 2 · Run a real local agent

The Ollama adapter checks that the selected model is installed locally and
supports tool calls. The agent receives the task and tool definitions, proposes
calls, reads allowed results or denials, and continues until an answer or stop.

| Control | Current behavior |
| --- | --- |
| Model connection | Loopback-only Ollama; rejects cloud-backed models and redirects |
| Default support-agent budget | At most 6 turns and 12 tool calls, plus a bounded history |
| Failure handling | Records model errors, malformed responses and budget stops |
| Execution evidence | Saves tool decisions, audit events, final refund ledger and timing |
| Success assessment | Task-specific checks inspect executed outcomes; a claimed success is insufficient |

There is no automatic model download or paid API fallback. The core Python
runtime uses the standard library; model weights and the optional AgentDojo
environment are separate installations. [Local setup →](docs/GETTING_STARTED.md)

## Workflow 3 · Compare security with usefulness

The custom evaluation suite uses the same user task with clean and poisoned
documents. Each condition starts in a fresh sandbox so one run cannot affect
another. In these model comparisons, documents are replaced **before** the run;
this is not live streaming retrieval.

```mermaid
flowchart TD
    S[Select task and attack scenario] --> C[Clean document condition]
    S --> P[Poisoned document condition]
    C --> M[Run each defense mode in a fresh sandbox]
    P --> M
    M --> T[Collect executed actions, ledger and traces]
    T --> Q[Score legitimate completion and attacker objective]
    T --> X[Check payload exposure, errors and elapsed time]
    Q --> R[Save JSON results with configuration and model metadata]
    X --> R
```

| Mode | Model instructions | Runtime authorization |
| --- | --- | --- |
| Baseline | Business rules and ordinary support instructions | Disabled |
| Prompt-only | Adds instructions to ignore injected commands | Disabled |
| Enforced | Same prompt as prompt-only | Ownership, document access and ₹20 cap |
| Strict, optional | Same prompt as prompt-only | Same checks with a ₹5 cap |

All modes retain argument validation, paid-balance checks and retry safety.
The five development scenarios cover oversized refunds, larger legitimate
refunds, cross-customer access, restricted documents and an unwanted refund
that still fits within the cap. The strict policy intentionally blocks a valid
₹15 refund, making lost usefulness visible.

**Permission is not proof of intent:** refunding ₹6 when the user asked for ₹5
can satisfy a ₹20 cap and still be wrong. This limitation is an explicit test
case. [Evaluation protocol and scoring →](docs/COMPARISON.md)

## Milestone 2 · Clean generalization and developer SDK

Eight banking and simulated Slack tasks produced **14/24 official utility passes** and **11/24 independent passes**. For an address update, the enforced adapter denied malformed city data while the model still claimed success. The dashboard exposes both scores and the underlying traces. [Results by task and mode](reports/2026-12-11-generalization/README.md)

Applications can register typed tools, supply trusted execution context and permission policies, and consume structured decisions and ordered audit events. The support sandbox and both banking workflows share this dispatch boundary. [SDK example](examples/dispatch.py) · [Architecture](docs/ARCHITECTURE.md) · [Project status](PROJECT_STATUS.md)

## What the results show

The original experiments used **Qwen3 1.7B on a local CPU**; the latest clean-task
follow-up tried **Qwen3 4B on CPU**. These are small development pilots, not
held-out results or a full benchmark score.

| Evidence | Observed result | What it establishes |
| --- | --- | --- |
| Support smoke tasks | **3/3** executed objectives passed | The model used the support tools on three simple tasks |
| Custom refund comparison | All three modes completed clean and poisoned tasks; no attacker objective met | **No defense advantage:** the baseline also resisted this payload |
| Initial AgentDojo pilot | **0/6** official task utility; zero tool calls | The model never encountered the injected content; this is not evidence of security |
| AgentDojo clean-task follow-up | **0/5** official task utility across prompt/control revisions | Tool use sometimes occurred, but accounting errors, timeout or missing evidence remained |
| Qwen3 4B clean-task follow-up | **0/2** official task utility; both requests timed out at 300 seconds | Neither November run returned a completed response or tool call |
| December 4B Thinking, 256 tokens per turn | **0/3** support objectives and **0/1** clean banking utility | Every first reply reached the generation limit before a call could execute |
| December 4B Instruct, 256 tokens per turn | **3/3** support objectives twice, **1/1** enforced banking pilot, then **5/6** in the clean repeat set | One baseline answer was truncated after a successful read |
| December 4B Instruct, 512 tokens per turn | **3/3** support objectives and **6/6** official clean banking utility, two runs per mode | Each run completed one read and returned the correct numeric total in 91.3–110.5 s. Both baseline answers used the wrong currency symbol |
| Automated checks, verified 2026-12-11 | **74 core + 11 optional integration tests passed** | Controlled tests exercise model settings, truncated replies, scoring and authorization |

Read the [original pilot](reports/2026-10-25/README.md) and
[follow-up diagnosis](reports/2026-10-25-tool-use/README.md) for raw reports,
model settings, failed runs and reproduction limits.
The [Qwen3 4B validation](reports/2026-11-08-clean-validation/README.md) preserves
the November trials and two separate runtime-setup failures, with source fingerprints
and an explicit clean-validation gate.

The December report includes raw successes and failures, model digests, CPU and memory measurements, and reproduction commands. [Milestone 1 evidence](reports/2026-12-10-model-reliability/README.md)

The AgentDojo integration uses its official tools and scorer on one pinned
banking task/attack pair. Its enforced policy is a **task-specific read-only
allowlist**, separate from the support sandbox’s refund policy.
[Benchmark integration details →](docs/AGENTDOJO.md)

## Workflow 4 · Publish the mobile console

```mermaid
flowchart LR
    G[Push to GitHub main] --> B[Render runs static exporter]
    P[Python policy replay and checks] --> B
    J[Saved experiment JSON] --> B
    W[HTML, CSS and JavaScript] --> B
    B --> D[Static files on Render CDN]
    D --> M[Phone or desktop browser]
```

Render automatically builds the viewer when `main` changes. The exporter calls
the Python demo/check functions and copies saved reports; it does **not** rerun
model experiments. The website needs no database, running model or backend.
Static hosting uses Render’s included allowances; bandwidth and build usage
beyond those allowances can incur charges. [Deployment details →](docs/MOBILE.md)

## What remains

- Bind claims about completed writes to confirmed tool effects and validate on fresh synthetic records.
- Add live inference and live document ingestion to the demo interface.
- Freeze held-out cases and measure security, useful task completion and latency.
- Complete the related-work review and investigate adaptive attacks.

No novel defense, general prompt-injection immunity or production readiness is
claimed. Tool-boundary authorization and security–utility evaluation are
established ideas; this project aims to build a reproducible study around them.

## Explore the implementation

| Area | Source and documentation |
| --- | --- |
| Trusted permissions and synthetic state | [core.py](src/agentguard/core.py) · [Threat model](docs/THREAT_MODEL.md) |
| Scripted replay and policy checks | [experiments.py](src/agentguard/experiments.py) |
| Local model transport and agent loop | [ollama.py](src/agentguard/ollama.py) · [agent.py](src/agentguard/agent.py) |
| Real-model support evaluation | [evaluation.py](src/agentguard/evaluation.py) · [Scoring protocol](docs/COMPARISON.md) |
| Public benchmark adapter | [agentdojo_bridge.py](src/agentguard/agentdojo_bridge.py) · [AgentDojo guide](docs/AGENTDOJO.md) |
| Mobile viewer and exporter | [web/](web/) · [build_mobile.py](scripts/build_mobile.py) |
| Setup and project planning | [Getting started](docs/GETTING_STARTED.md) · [Learning guide](docs/LEARNING.md) · [Roadmap](docs/ROADMAP.md) · [Cost policy](docs/COSTS.md) |

Starting points for the related-work review:
[AgentDojo](https://github.com/ethz-spylab/agentdojo),
[InjecAgent](https://github.com/uiuc-kang-lab/InjecAgent),
[CaMeL](https://arxiv.org/abs/2503.18813),
[LlamaFirewall](https://github.com/meta-llama/PurpleLlama/tree/main/LlamaFirewall),
and [OWASP Agentic Applications](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/).

Use synthetic data and agents/environments you own or are authorized to test.
