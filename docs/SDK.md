# AgentGuard Python SDK 0.7.0b2

Copyright 2026 Laksh Nagori. Original AgentGuard contributions are licensed under [Apache 2.0](https://github.com/laksh150806/AgentGuard/blob/main/LICENSE). See [NOTICE](https://github.com/laksh150806/AgentGuard/blob/main/NOTICE) for third-party terms. Historical research artifacts, upstream tasks and model weights are excluded from this grant.

## Install and run

Start in a checkout of this repository with Python 3.11–3.13 on Linux. The core has no runtime package dependencies. There is no public release.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
python examples/beta_walkthrough.py
python examples/workflow.py
python examples/frameworks.py python generic ollama
```

The [workflow example](../examples/workflow.py) archives one synthetic item. It pauses for approval, verifies a single change and rejects a different item. [Build verification](../scripts/check_dist.py) requires the development tool `build`. Run `python scripts/check_dist.py` to build the sdist and wheel and install each under a temporary directory. The example programs are in the checkout.

## Register the host boundary

```python
from agentguard import (
    Authority, Decision, Dispatcher, ExecutionContext, HostFacts,
    IntentContract, Policy, State, Tool, Workflow, scalar_schema,
)

items = []
approved = {}
intent = IntentContract("archive", {"item": "sample"},
                        required_evidence={"catalog"}, preconditions={"open"})
policy = Policy.from_json('{"version":1,"tools":{"archive":{"access":"write","approval":true}}}')

def facts():
    return HostFacts(intent, {"catalog"}, {"open"},
                     approved_tool="archive", approved_arguments=approved.copy())

def save(context, args):
    items.append(args["item"])
    return Decision(True, "stored")

tool = Tool("archive", scalar_schema({"item": str}), save, snapshot=items.copy,
            verify=lambda old, new, args: new == old + [args["item"]])
dispatcher = Dispatcher(ExecutionContext("operator", {"archive"}), [tool],
                        authority=Authority(facts, policy))
request = dispatcher.request(("archive",))
action = Workflow(request, "archive", {"item": "sample"}, timeout=60)
assert action.run().state == State.APPROVAL
assert items == []
approved.update(item="sample")  # Simulated independent operator approval
result = action.run()
assert result.state == State.VERIFIED
assert action.run() == result and items == ["sample"]
print(result.receipt.export(), dispatcher.audit, request.response(None))
```

The example uses fixed synthetic host facts. In an application, authenticate the principal, retrieve fresh evidence, validate its provenance and build the exact contract independently of generated content. Load policy JSON with `Policy.from_json(path.read_text())`. Treat facts as trusted application state. Bind approval to the principal, operation and exact arguments, and recheck expiry and revocation in the facts provider. Never expose this provider, the approval store, the request or the no-argument run method as a tool.

A host may use `action.retrieve("lookup", {}, attempts=2)` with a separately registered, permitted, side-effect-free read handler. Record validated evidence in the host facts. A read result alone grants no permission. The dispatcher revalidates the exact contract, permissions, policy, evidence, approval and state verifier at execution. An intent containing a numerical range requires a new exact host commitment before workflow execution.

## Proposals and recovery

Send explicit untrusted proposals through `submit(action, {"name":"archive","arguments":{"item":"other"}})` from `agentguard.integrations` on a fresh operation. A mismatched item is denied. A different proposal for an already finished operation raises `WorkflowError`. An optional model reminder never grants authority. Only the host can choose to submit its independently established exact operation when no proposal was made.

Inspect `action.outcome` and `result.history`. A pending, approval-required or clarification-required action may be cancelled. Recheck waiting actions by calling run again after obtaining trusted facts. A deadline gates entry, including after snapshot collection. Set transport deadlines in handlers because Python cannot safely interrupt side effects. A handler timeout or partial change requires reconciliation. Never retry an uncertain write. Use `action.reconcile(lookup)` with a read-only host lookup by receipt that returns True for independently proven completion, False for proven terminal nonexecution and None while uncertain. The original receipt and response remain unchanged. Reconciliation never repeats the handler.

By default idempotency is scoped to a workflow object. Share it across duplicate deliveries and threads. A strict dispatcher permits at most one authorized write attempt. Use a new dispatcher for a different operation. Across workers and restarts the application must provide durable operation IDs and atomic deduplication at the downstream service. A fresh object cannot detect an earlier process's side effects.

## Durable operations on one POSIX host

Run `python examples/durable.py` for a complete synthetic restart example. The host sets a private file path, tenant and stable operation key. Bootstrap **once** with `Journal(path, tenant, initialize=True)`. It refuses an existing file. Normal startup uses a previously initialized database. A missing database fails closed. Never initialize a new journal automatically after a missing-file error.

```python
from agentguard import Journal, State

journal = Journal(path, tenant)
operation = journal.action(operation_id, request, "archive", {"item": "sample"})
record = operation.run({"item": "sample"})
print(record.sequence, record.state, record.receipt_id)
```

Supply the strict request from the registration example, with a fresh dispatcher after restart, current authority and the same authenticated principal. Register exact host terms independently. Pass only explicitly validated proposals. A host may call run without a proposal solely for an independently authorized operation. A mismatch raises JournalError. Binding a new principal, tool or different arguments to the same tenant key fails. Never give the agent control of operation IDs or the authority to create a fresh key on redelivery.

- Inspect `operation.history()` under current authorization. A verified prior result references the original receipt. No fresh receipt is fabricated. Store the original receipt securely if the application needs it later.
- Use `operation.cancel()` before a claim or while awaiting approval or clarification. An executing write cannot be cancelled. For explicit approval, bind the exact approval in host facts and run again. This rechecks current policy.
- An executing record may belong to a live worker. During a quiescent period call `operation.recover()` to mark an abandoned claim uncertain. A busy journal raises JournalError. A storage error may raise sqlite3.Error or OSError. Stop and investigate the journal before considering further work.
- Call `operation.recover(lookup)` with a trusted, read-only application function receiving the Record. Bind lookup to the external operation ID. True requires independent proof of completion. False requires terminal proof of nonexecution. None leaves uncertainty unresolved. The method never invokes a tool. A reconciliation without a receipt does not mint one.
- Keep the database and guard file on local storage with working file locks. Protect backups and preserve all keys for the entire delivery window. Never replace, roll back, alias or truncate a live file. The journal does not protect writes made through another route, another key or another host. Use atomic downstream idempotency for remote effects.

## Optional adapters

```sh
python -m pip install '.[langchain,langgraph,agents]'
python examples/frameworks.py langchain langgraph agents
```

[Runnable examples](../examples/frameworks.py) create a fresh synthetic workflow for each case. Every framework passes a proposal through the same boundary. The examples use no model service credentials.

| Application | Interface | Scope of verification |
| --- | --- | --- |
| Python | `action.run(explicit_args)` | Local strict dispatcher and state verification |
| Generic tool caller | `submit(action, proposal)` | Explicit name and dictionary, one operation |
| LangChain Core | `langchain_tool(action, schema, description).invoke(args)` | StructuredTool invocation with 1.9.6 |
| LangGraph | `graph.add_node("guard", langgraph_node(action))` | Compiled StateGraph invocation with 1.3.6 |
| OpenAI Agents SDK | `agents_tool(action, schema, description)` | FunctionTool callback with 0.29.0, no remote runner |
| Ollama | `ollama_response(action, response)` | Protocol fixture and one [live local trial](../reports/m5/ollama-adapter.json) |

Run `python examples/ollama_workflow.py artifacts/archive.json` from a checkout with the pinned model and runtime already available and an existing output directory. Choose an unused filename. The script sends one synthetic archive request to loopback and saves the raw turn and verified state.

A local Ollama application can use `OllamaClient` from `agentguard.ollama` with an installed tag and expected digest. Pass the result of `client.chat(messages, tools)` to `ollama_response`. Multiple calls, truncation and missing proposals fail closed. No model download is performed. These checks cover the tested adapters and versions. Review a framework's tracing and network settings independently.

## Receipts and monitoring

`request.response(raw_text)` confirms only verified expected writes. Use exported receipts for logs. Private receipts include principal and validated arguments. The host retains the authoritative state. See [monitoring setup](MONITORING.md) for credentials and the runnable synthetic producer. Bind `telemetry=Telemetry(local_exporter(token), {"archive":"archive"})` when constructing the dispatcher. Use non-sensitive aliases only. Delivery failures increment the failure counter. Never retry a write to repair monitoring.

## Public API by responsibility

| Interface | Host responsibility |
| --- | --- |
| Tool, scalar_schema, Decision | Declare input types and supply a guarded handler with independent state verification. |
| ExecutionContext, HostFacts, IntentContract, Authority | Bind authenticated identity, grants, permitted values, evidence, preconditions and approval. |
| Policy.from_json | Validate the versioned declaration before constructing the dispatcher. Treat validation errors as a configuration stop. |
| Dispatcher.request, ExecutionRequest.execute | Open a request and dispatch one exact proposal. Preserve the same request for its response. |
| Workflow.run, cancel, reconcile | Inspect Outcome.state and receipt. Handle WorkflowError without guessing or reissuing effects. |
| Journal.action, DurableAction, Record | Claim stable tenant-scoped keys on local disk. Handle JournalError by stopping writes. Recover using authoritative application evidence. |
| ExecutionReceipt.export, AuditEvent | Export only reviewed redacted fields. Restrict access to private objects. |
| ExecutionStore, StoredAction, EventExporter | Structural integration protocols. Custom implementations must preserve the documented semantics. |
| Telemetry, local_exporter | Emit optional redacted events. Handle delivery failures independently. |

Try the [guided installation](QUICKSTART.md), [uncertain example](../examples/uncertain.py) and [upgrade notes](../CHANGELOG.md). Built-in persistence and provisioning require POSIX.
