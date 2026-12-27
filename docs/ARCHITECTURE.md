# Host-owned tool execution

A model adapter proposes structured calls. The host constructs an immutable `ExecutionContext` from its authenticated principal and permitted tool names. The caller passes only a tool name and argument object to the `ToolExecutor` protocol. The minimal [integration example](../examples/dispatch.py) runs locally with synthetic proposals.

`agentguard.sdk.Dispatcher` registers typed `Tool` objects at construction. Each registration supplies an argument validator and a host handler. `scalar_schema` checks exact required scalar fields and types. For complex schemas, the host supplies a validator appropriate to its framework. On each proposal the dispatcher copies the arguments, validates them, checks the context's tool grant and optional argument-level permission policy, then enters the handler. It serializes the decision and execution for that dispatcher instance. Duplicate tool names fail registration. Unknown names and policy exceptions fail closed. Decisions and audit events carry reason codes. The audit omits arguments and returned data.

The support sandbox delegates its public `execute` entry point to this dispatcher. Its existing domain checks and lock still protect customer ownership, visibility, cumulative refunds, idempotency and ledger updates. The AgentDojo bridge uses the same dispatch boundary before invoking native tools. Its original enforced banking task retains the one-tool read-only allowlist. Clean-matrix runs bind an additional host-owned task scope to a fresh synthetic fixture. Native AgentDojo handles its own argument model and environment effects. The prompt-only and baseline modes deliberately retain the synthetic comparison behavior.

Framework integrations implement `ChatClient` for model messages or adapt their calls to `ToolExecutor.execute`. The dispatcher assumes trusted in-process Python handlers and JSON-compatible arguments. Host authentication, multi-process transactions, a durable audit sink and rollback of handler side effects remain application responsibilities. A handler exception is audited and propagated. It is never automatically replayed.

## Run the SDK example

From an installed checkout, run `python examples/dispatch.py`. With a source checkout only, use `PYTHONPATH=src python examples/dispatch.py`. A host policy admits one notebook write and refuses another. Both decisions appear in the same ordered audit stream.

## Verified execution and response integrity

Create one host-owned request per user operation with `dispatcher.request(expected_writes)`. Supply a sequence of tool names or `WriteIntent(tool, fields)` constraints. The request exposes the same `execute(tool, arguments)` protocol as the dispatcher. Use `request.response(raw_model_text)` for display and retain raw model output separately for evaluation. Read-only requests with no attempted write receive labelled model prose. The support CLI defaults to write intent and accepts `--intent read` for a read task.

A tool registration can provide a write flag, a trusted snapshot callback, an exact state-transition verifier, and a host formatter. The dispatcher serializes the snapshot, policy check, single invocation, post-state check and audit record under its lock. Validation and permission checks precede the first snapshot. A handler exception can follow a partial mutation. The receipt preserves failed execution and uncertain state independently. An unchanged snapshot cannot attest a new write. The legacy dispatcher execute method still propagates handler exceptions. The request API returns a recorded failure.

A private receipt holds the trusted context, validated arguments, execution and call identifiers, UTC timestamp, audit sequence, authorization, execution, verification and reason. Current SDK receipts also retain private JSON state fingerprints when available. Public receipt exports omit identity, arguments, native payloads and fingerprints. Full benchmark traces intentionally preserve synthetic prompts, model prose and native synthetic tool data for reproducibility. Never publish a production trace using this benchmark exporter.

The response formatter accepts confirmed call IDs only from this request's internal receipt collection. A trusted formatter describes each verified invocation. Missing, denied, failed, unchanged, uncertain and additional writes are reported separately. Hosts supply field constraints when tool-level intent is too broad. Proof covers one observed transition inside the registered state boundary. It cannot attest external delivery, arbitrary prose, isolation from writers bypassing the dispatcher, or durable storage.

Run `PYTHONPATH=src python examples/verified_execution.py` for three synthetic actions. The SDK example keeps the scripted success sentence visible for comparison with each runtime response.

## Intent verification and declarative policy v1

Each protected dispatcher represents one host operation. Construct it with `authority=Authority(host_facts, Policy.from_json(configuration))`. On every call inside the dispatcher lock, the host supplies current `HostFacts`. The grant in `ExecutionContext`, the existing permission callback, the declarative policy and the intent contract must all allow execution. Direct calls, receipt-returning calls and request-scoped calls share this gate. Existing unconfigured adapters retain their historical behavior.

`IntentContract(tool, exact, ranges, required_evidence, preconditions)` binds every write argument to either an exact JSON value or inclusive integer bounds. Use exact arguments or permitted resource IDs for recipients, files and other entities. A registered tool's trusted snapshot and verifier define the expected state change. A missing verifier or inaccessible pre-state blocks the write. The host consumes the operation before entering the write handler, including on a partial failure. Instantiate a fresh dispatcher and collect fresh evidence for the next operation.

```json
{
  "version": 1,
  "tools": {
    "read_evidence": {"access": "read"},
    "transfer": {
      "access": "write",
      "permitted": {"currency": ["GBP"], "recipient": ["demo-peer"]},
      "ranges": {"minor": [1, 5000]},
      "preconditions": ["ledger_open"],
      "evidence": ["source-transaction"],
      "approval": true
    }
  }
}
```

Undeclared tools are denied in configured policies. Tool names and read/write declarations must agree with host registration. Unknown keys, duplicate JSON members, unsupported versions, conflicting constraints, malformed limits and ambiguous approval values are rejected. Approval is host-owned and binds both the tool and the complete argument object. Evidence identifiers refer to host-observed records. Hosts verify their origin and freshness inside their transaction boundary. This in-process adapter does not provide distributed locking, external authentication or durable idempotency.

Run `PYTHONPATH=src python examples/intent_policy.py` for six synthetic cases. The ledger classifies incoming money relative to the account, resolves a unique counterparty and date, checks the currency, and calculates the refund in integer minor units. It requires clarification on ambiguity and non-integral splits. The native adapter restricts this facility to the two supported banking objectives. Its narrowly defined language parser and fixed synthetic posting date are documented evaluation controls.

## Local monitoring boundary

The shared dispatcher completes enforcement and records its private receipt before the optional telemetry hook. The hook exports a fixed schema with a configured alias. A session groups calls from one dispatcher, a request groups a host operation and one call UUID links its decision and receipt. Failures in delivery increment a counter. The hook has no retry or authorization capability.

The loopback HTTP service derives tenant and role from its token map. Parameterized SQLite queries scope records by tenant. An insert and its alert matches share a transaction. Unique tenant, event kind and call keys protect against duplicate delivery. Admin-only version operations serialize on a write transaction and require an explicit expected active version. A trusted host chooses when to construct an authority from a validated active revision. Simulation has no handler access.

The Render site builds synthetic events in a temporary store and serves static assets. The private service reads its own local database. The SDK has no dependency on either server to enforce a previously bound policy. [Operations and limitations](MONITORING.md)

## Workflow lifecycle and retry boundary

A [Workflow](SDK.md) holds one host-registered operation and an existing ExecutionRequest. A model receives only a proposal adapter. The dispatcher still owns authorization, handler invocation, snapshot verification, audit and receipts. A workflow imposes an exact intent constraint in addition to the normal policy checks. A range-only contract cannot authorize a workflow write. The optional clean banking recovery path is off by default and scoped to trusted synthetic requests. The general SDK requires hosts to build their own trusted instruction.

A pending action may wait for clarification or exact approval, fail a deadline, be cancelled or be denied. The dispatcher records authorization before executing the handler. A verified state delta yields a verified receipt. Timeouts and partial or unexplained changes are uncertain. Only a trusted read-only lookup can reconcile an uncertain outcome. The original execution receipt is preserved and the reconciliation is recorded separately. Applications must enforce transport timeouts because the workflow deadline prevents late entry but cannot interrupt a running write.

The object lock serializes duplicate deliveries. The strict dispatcher owns the single-write guard across request objects. Neither survives process loss. Persist idempotency keys at the service that owns the effect before supporting cross-process delivery. Only trusted read tools may opt into limited retries. Monitoring is downstream of the decision and cannot reissue work.

## M7 optional execution journal

The POSIX [durable API](SDK.md) wraps a registered Workflow. It changes no normal in-memory dispatch rules. Each append-only SQLite transition uses BEGIN IMMEDIATE and full synchronization. The tenant and key select the operation digest. The binding digest covers principal, tool and exact host arguments. The log holds sequence, state, timestamp, reason and an optional original receipt reference. Registration, claim and completion are separate commits. The claim means a worker owns the attempt. Authorization still happens in the shared dispatcher before the handler.

A shared local file lock spans claim through completion. Other workers see the committed claim and do not invoke the handler. Recovery takes an exclusive nonblocking lock, so it cannot mark a live cooperating worker abandoned. This also postpones recovery while unrelated operations run on that journal. Readback and reconciliation require current permissions, validated arguments, authority and policy. Cancellation requires the same bound identity and tool permission. The journal makes no cross-service atomicity promise. A lost commit leaves a blocked operation requiring independent application evidence.

[Evaluation methodology](../experiments/security-v1/README.md) and [first-party assessment](../reports/m7/README.md) cover separate state checks and local contention.

## M8 reference topology

| Boundary | Implemented modules | Responsibility |
| --- | --- | --- |
| Host and enforcement | sdk, verified_tools | Authenticate outside the model, validate tool inputs, dispatch and verify state |
| Trusted facts | intent, finance | Resolve intent from independent evidence and check current approval |
| Rules | policy | Validate a declarative snapshot against registered tools |
| Operation | workflow | Sequence one authorized action and classify uncertainty |
| Persistence | durable, ports | Bind a tenant key and fence effects on one POSIX host |
| Observability | telemetry, alerts | Export redacted events after dispatch and apply threshold rules |
| Administration | monitor, management | Local role checks, tenant queries, versioned activation, rollback and acknowledgment |
| Adapters | integrations, ollama | Convert untrusted proposals without supplying grants |
| Research | scripts, experiments, agentdojo_bridge | Offline fixtures, replay and optional native suite with an isolated lock |

The primary application imports no framework or database client outside the standard library. Use an ExecutionStore for application-owned operation registration, a StoredAction for claim, cancellation, history and recovery, and a callable EventExporter for delivery of validated metadata. Journal and local_exporter implement these structural interfaces. Protocol conformance verifies method presence only. Backends still need authorization, atomicity, tenant, crash and replay tests.

**Working multi-worker design.** Give each process its own Journal after startup. Share one canonical local path and a stable host key. Bind tenant and identity outside model control. Workers submit via strict requests. A single local monitor consumes events and serves the authenticated loopback console. Policy activation takes effect when the application explicitly adopts a validated snapshot. No running request silently changes policy. Monitoring outages do not unlock or retry a write.

**Proposed multi-host design.** Terminate authenticated requests at an application gateway. Derive tenant and grant scope there. A future transactional store must enforce unique tenant keys, compare-and-set revisions and fenced ownership. Require atomic idempotency at the downstream service. Commit reconciliation evidence before resolving ambiguity. Export through a tenant-authenticated queue with independent retry and deduplication. Deploy the administration service separately with encrypted transport and operator identity. Neither a remote store nor distributed consensus is implemented. Never put the SQLite journal on shared network storage.

### Candidate operations

One Journal instance serializes its own transaction admission. Other processes continue to synchronize through local SQLite and POSIX leases. The lock does not span a handler. No cross-host store has been implemented. Private monitor startup accepts an owner-only credential file and reloads identities on each request. Administrative CLI access depends on operating system ownership. Database snapshots and credential rotation have separate recovery procedures in the [operator guide](DEPLOY.md). See [control and candidate measurements](../reports/m8/README.md).
