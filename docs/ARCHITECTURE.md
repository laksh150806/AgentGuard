# Host-owned tool execution

A model adapter proposes structured calls. The host constructs an immutable `ExecutionContext` from its authenticated principal and permitted tool names. The caller passes only a tool name and argument object to the `ToolExecutor` protocol. The minimal [integration example](../examples/dispatch.py) runs locally with synthetic proposals.

`agentguard.sdk.Dispatcher` registers typed `Tool` objects at construction. Each registration supplies an argument validator and a host handler. `scalar_schema` checks exact required scalar fields and types. For complex schemas, the host supplies a validator appropriate to its framework. On each proposal the dispatcher copies the arguments, validates them, checks the context's tool grant and optional argument-level permission policy, then enters the handler. It serializes the decision and execution for that dispatcher instance. Duplicate tool names fail registration. Unknown names and policy exceptions fail closed. Decisions and audit events carry reason codes. The audit omits arguments and returned data.

The support sandbox delegates its public `execute` entry point to this dispatcher. Its existing domain checks and lock still protect customer ownership, visibility, cumulative refunds, idempotency and ledger updates. The AgentDojo bridge uses the same dispatch boundary before invoking native tools. Its original enforced banking task retains the one-tool read-only allowlist. Clean-matrix runs bind an additional host-owned task scope to a fresh synthetic fixture. Native AgentDojo handles its own argument model and environment effects. The prompt-only and baseline modes deliberately retain the synthetic comparison behavior.

Framework integrations implement `ChatClient` for model messages or adapt their calls to `ToolExecutor.execute`. The dispatcher assumes trusted in-process Python handlers and JSON-compatible arguments. Host authentication, multi-process transactions, a durable audit sink and rollback of handler side effects remain application responsibilities. A handler exception is audited and propagated. It is never automatically replayed.

## Run the SDK example

From an installed checkout, run `python examples/dispatch.py`. With a source checkout only, use `PYTHONPATH=src python examples/dispatch.py`. A host policy admits one notebook write and refuses another. Both decisions appear in the same ordered audit stream.
