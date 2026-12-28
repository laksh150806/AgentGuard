# Your first protected action in five minutes

Use Linux, Python 3.11–3.13 with venv and pip, Git and a private working directory. Start from a reviewed checkout. Source builds need setuptools 68 or newer available to pip. No model, payment service or API key is involved. Keep all data fictional.

## 1. Install

```sh
git clone https://github.com/laksh150806/AgentGuard.git
cd AgentGuard
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-deps .
python -c 'import agentguard as ag; print(ag.__version__)'
python examples/beta_walkthrough.py
```

Expect 0.7.0b2, two redacted receipts and “Local audit events 4”. The [walkthrough](../examples/beta_walkthrough.py) starts a temporary loopback monitor, checks approvals on two requests and uses different role credentials for delivery and audit. The first receipt shows authorized, executed and verified. The mismatched proposal shows denied and skipped. The temporary database and tokens are removed at exit. For a persistent browser session see step 5. The earlier workflow-only [local trial](../reports/m8/onboarding.json) took 2.84 seconds with an existing wheel, including virtual environment creation, installation and the first example. It excludes checkout, build and reading time.

## 2. Inspect the host boundary

Open [workflow.py](../examples/workflow.py). The host registers archive with a string schema, snapshot and verifier. The verifier expects exactly one appended item. Only the application grants operator access. The intent fixes the item to sample, requires catalog evidence and checks that the store is open.

Start with this policy passed to Policy.from_json.

```json
{"version":1,"tools":{"archive":{"access":"write","approval":true}}}
```

Keep approval enabled. Change the proposal to a different item, leaving the host contract unchanged. The dispatcher refuses it. Withhold catalog evidence and the original action cannot execute either. Restore the file before continuing. Never construct approved_arguments from the model output. Authenticate an operator, bind their decision to the specific action and expire approvals in the host.

## 3. Handle lost acknowledgements

```sh
python examples/verified_execution.py
python examples/uncertain.py
python examples/durable.py
```

The first script compares identical success prose after success, denial and failure. The second reports uncertain until the host checks the isolated store. The third opens a journal twice and demonstrates one handler invocation. Never infer failure from a timeout. Keep an unresolved key blocked if the authoritative result is unavailable.

## 4. Connect an adapter

```sh
python examples/frameworks.py python generic ollama
python -m pip install '.[langchain,langgraph,agents]'
python examples/frameworks.py langchain langgraph agents
```

The first command includes a protocol fixture. The second set invokes real local framework objects with synthetic proposals. No remote runner is involved. Use separate environments to avoid dependency conflicts. See [exact tested versions](../reports/m7/frameworks.txt), [SDK reference](SDK.md) and [pinned local model example](../examples/ollama_workflow.py).

## 5. Inspect activity

Follow [private installation](DEPLOY.md) and the [synthetic producer walkthrough](MONITORING.md). Use only the ingest key for the producer. Inspect the session and receipt as a reader. Switch to a separate admin key only for authorized policy changes. The public website cannot access this local history.

## Common questions

- **Module missing?** Check that python -m pip and python use the same virtual environment. Install from the checkout, not a similarly named registry package.
- **Action pending?** Inspect the receipt and trusted facts. Confirm evidence, identity and exact approval before continuing.
- **No activity?** Verify /ready, token role, tenant and the exporter failure counter. Never replay a write to repair telemetry.
- **Can two hosts share the journal?** No. Use one local filesystem. See [architecture](ARCHITECTURE.md).
