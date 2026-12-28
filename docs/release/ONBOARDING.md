# Private evaluation rehearsal

Owner-only preparation. There is no enrollment, license grant, supported registry installation or permission to share the candidate. External evaluators must wait for explicit clearance. Keep fictional records on one trusted Linux host with Python 3.11–3.13 and a local disk. No model, API key or cloud account is needed.

## Disposable first session

Use an approved checkout or a local copy of the reviewed source archive. Verify the exact archive hashes before use. Start from the extracted root in a fresh directory, outside any existing service installation.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-deps .
python examples/beta_walkthrough.py
python examples/uncertain.py
python examples/durable.py
```

The first program provisions a temporary loopback service and removes it at exit. Check both approval pauses, a verified archive and a mismatched proposal with a denied, skipped receipt. The terminal should report four local audit events. The second program demonstrates uncertainty resolved by independent evidence. The last program checks that a second delivery sees the original result without another handler entry.

If any result differs, stop. Keep the version, OS, stage and sanitized expected versus observed outcome. Never send a credential, database, real user prompt or private receipt. Follow [private disclosure](../../SECURITY.md) for suspected security issues. Ordinary synthetic setup questions can use the repository support template after access approval.

## Optional persistent console

In a fresh checkout follow [local deployment](../DEPLOY.md). Use a distinct private directory and viewer credentials for the monitor. Verify readiness and check that an unauthenticated event request returns 401. Review only the synthetic tenant's event history. Do not expose a port, forward the console or use a production tool. If storage disappears, stop the service and follow the recovery guide.

## Exit

Stop the service and remove disposable environments when finished. Revoke any evaluation access and rotate scoped tokens. Retire the synthetic database only after checking that no write is unresolved. Document any retained records and their deletion date with the owner. Suggested voluntary feedback covers setup step, Python minor version, adapter and whether the user could distinguish denial from uncertainty. Do not provide personal contact details or environment dumps.
