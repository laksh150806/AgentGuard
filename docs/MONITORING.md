# Local monitoring and SDK integration

For a disposable first run follow the [walkthrough](QUICKSTART.md). For persistent use follow the [file-based setup](DEPLOY.md), which supports credential rotation. Choose one setup per directory and port.

## Alternative ephemeral environment credentials

Run from a Linux source checkout with Python 3.11–3.13. The authenticated service binds to 127.0.0.1. Use a private local directory for its database. The commands below use Bash. They generate separate random administration, viewing and ingestion credentials. Keep tokens in the local shell and out of issue reports and commits.

```bash
export PYTHONPATH=src
export AGENTGUARD_INGEST="$(python -c 'import secrets; print(secrets.token_urlsafe())')"
export AGENTGUARD_ADMIN="$(python -c 'import secrets; print(secrets.token_urlsafe())')"
export AGENTGUARD_VIEW="$(python -c 'import secrets; print(secrets.token_urlsafe())')"
export AGENTGUARD_TOKENS="$(python - <<'PY'
import os,json
print(json.dumps({os.environ['AGENTGUARD_'+suffix]:['lab',role]
                  for suffix,role in [('ADMIN','admin'),('VIEW','read'),('INGEST','ingest')]}))
PY
)"
mkdir -p artifacts/private
python -m agentguard.monitor --db artifacts/private/monitor.db --days 30 --rate 600 &
monitor_pid=$!
curl --retry 5 --retry-connrefused http://127.0.0.1:8765/health
python examples/monitored_agent.py
```

Open [the local console](http://127.0.0.1:8765/) on the same computer. For an interactive local session, display the admin token with `printf '%s\n' "$AGENTGUARD_ADMIN"` in a private terminal and paste it into the login form. The console keeps the token in page memory. Disconnect reloads the page. Use the viewer credential for read-only access. Stop the service with `kill "$monitor_pid"`. Restart with the same path and tenant name to recover events and settings. Pass only the ingestion credential to an actual SDK process.

## Event flow

```python
from agentguard.sdk import Dispatcher
from agentguard.telemetry import Telemetry, local_exporter

sink = Telemetry(local_exporter(ingest_token), {"my_registered_tool": "lookup"})
dispatcher = Dispatcher(context, tools, authority=authority, telemetry=sink)
request = dispatcher.request(("my_registered_tool",))
decision = request.execute("my_registered_tool", arguments)
display = request.response(raw_answer)
```

A dispatcher groups calls into a session. The request ID groups calls within that session. A completed call emits one envelope carrying the proposal alias, schema result, intent status, authorization, reason code, execution, verification, wall time and thread CPU microseconds. Call, decision and receipt share one UUID for one-to-one correlation. Direct execution uses the session identifier as request ID. Events are recorded after dispatch, so in-flight and idle sessions have no separate heartbeat. Receipt verification reports the emitting host's observation. The collector trusts authorized producers and does not independently inspect their state.

Use non-sensitive aliases. The exporter leaves out principals, arguments, prompt text, tool payloads, private reasons and state hashes. An explicit host assertion via `request.report_unsupported_claim(call_id)` adds a linked claim signal. It never sends answer text. It requires a call ID. The dispatcher cannot classify arbitrary prose or attach a signal to an entirely empty request. Custom exporters accept a validated dictionary. The loopback exporter runs synchronously, has a one-second socket timeout and does not follow redirects or retry. Export failures increase `sink.failures`. The original decision stands. Applications should check the counter and investigate gaps.

## Permissions and operations

Supply `AGENTGUARD_TOKENS` as a JSON object mapping 32–128 character URL-safe random tokens to pairs of tenant name and role. Tenant identity comes from this map. Service routes use a Bearer token. Only static assets and the health check are public. Requests require the local origin when an Origin header is present. There is no CORS grant. This is a loopback development service for trusted local users. SQLite is plaintext and needs filesystem protection.

- Ingest tokens can POST JSON to `/api/events`. Duplicate delivery of an identical tenant, call ID and kind is idempotent. Conflicting reuse fails. The service limits bodies to 64 KiB. Rate limits use one-minute buckets per credential and a shared anonymous bucket.
- Read and admin tokens can GET `/api/events` with limit 1–500 and exclusive descending cursor `before`. Exact filters include session, request, call, authorization, execution, verification, reason, kind and tool. The console refreshes every five seconds while visible. Metrics and investigations describe loaded rows. Audit export pages through retained events for the tenant. Live changes and expiration may affect long exports.
- Read and admin tokens can GET `/api/policies` and `/api/alerts` and simulate or validate a policy. Only admin can save, activate, roll back and acknowledge. Draft simulation evaluates declarative rules with empty host facts. Compare active and selected JSON before confirming a change. The active revision must match the expected revision at commit time. Change history stores the operation, previous revision, selected revision, timestamp and a pseudonymous token fingerprint. Policy texts must contain only non-sensitive configuration.
- A trusted local application explicitly loads `Store(path).active_policy(tenant)` when constructing a new `Authority`. It should fail closed if loading fails. Existing dispatchers use their bound policy snapshot. The management console has no ability to grant a running application's approval or replay an action. Its queue shows recorded approval requirements. A host must reconcile outstanding requests and bind an approval to exact arguments.
- The retention sweep removes events and alerts every minute after the configured number of days. Policy versions and change records persist for rollback. SQLite reuses freed pages. Plan storage and backups accordingly.

Configure alert rules with `AGENTGUARD_ALERTS`, for example `{"denials":3,"minimum_calls":10,"failure_percent":30,"window_seconds":300}`. These are the defaults. An optional `enabled` array selects among `repeated_denial`, `unexpected_tool`, `invalid_proposal`, `unsupported_claim`, `duplicate_attempt`, `uncertain`, `policy_violation` and `failure_rate`. The rate rule uses authorized calls in the tenant window and evaluates on failures. Every matching arrival can generate an alert. Acknowledgment records a reviewer and timestamp. There is no statistical threat model.

## Verification

Run `python scripts/measure_monitor.py` for a disposable local measurement. The browser check uses Playwright and an installed Chromium browser as development tools. Run `python scripts/check_monitor.py` for the private service and `python scripts/check_monitor.py https://agentguard-laksh.onrender.com/monitor/` for the public demonstration. The optional AgentDojo environment can run `python scripts/verify_history.py` for offline trajectory checking.

## Workflow observations

The Workflows tab displays recorded state paths in the loaded events. Dispatch events may include a bounded list of lifecycle states. A separate workflow observation records cancellation, pre-dispatch failure, prior-write rejection or reconciliation. Its call field is a unique event ID. There is no new authorization or execution and only a reconciliation references the original receipt. The collector excludes these observations from dispatch counts and threshold alerts. Host observations are emitted at dispatch completion or the corresponding host transition. The console cannot interrupt an executing handler. Approval and reconciliation remain trusted application operations.
