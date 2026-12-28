# Operate a private monitor on Linux

Use a dedicated unprivileged account, local disk and Python 3.11+ with venv. The SDK and enforcement run without a monitor. Keep the existing Render site static. Never proxy this local HTTP server onto a network. It assumes trusted host administration and loopback transport.

## Start from the checkout

```sh
sh scripts/install.sh
sh scripts/start.sh
# From another terminal
sh scripts/health.sh
```

Open http://127.0.0.1:8765/ on this machine. The installer creates artifacts/private with owner-only permissions on first use. For another path export AG_DATA before both commands. An existing directory is left alone. Provision a new private directory explicitly with `.venv/bin/python -m agentguard.admin init artifacts/private`. Do not reinitialize a broken installation.

Read tokens.json privately with a local editor. Each random key maps to a tenant and role. Give only the read key to a viewer, the ingest key to an event producer and the admin key to a policy operator. Never paste these into shell history, issues or URLs. Use [the monitoring guide](MONITORING.md) for the synthetic producer and version activation. File configuration supersedes environment credentials. Rotate a role with `.venv/bin/python -m agentguard.admin rotate artifacts/private read`. Replace client secrets. Old credentials fail on subsequent requests. Existing requests may finish. Operations record requests, not proof of filesystem replacement. The private directory owner controls all roles.

## Optional Linux container

After installation, stop the native server. Match the non-root UID and GID visible inside the container to the mounted directory owner. Copy .env.example to .env if needed. Compose uses host networking to preserve loopback binding without publishing ports. This grants access to host networking and assumes a trusted image. Rootless network namespaces may make host loopback inaccessible. Use native startup in that case.

```sh
docker compose config -q
docker compose up --build -d --wait
docker compose ps
sh scripts/health.sh
docker compose down
```

## Offline upgrade and recovery

Stop all writers, including SDK workers. Keep snapshots on encrypted, restricted storage. This example stages a recovery drill with unused filenames.

```sh
. .venv/bin/activate
cd artifacts/private
python -m agentguard.admin backup monitor.db before.db
python -m agentguard.admin restore before.db recovered.db
python -m agentguard.admin migrate recovered.db
python -m agentguard.monitor --require-existing --db recovered.db --tokens-file tokens.json
```

Startup and migrate apply the additive monitor schema v1 to v0. Unknown versions fail closed. Check readiness, tenant-scoped history and active policies before switching database paths. Keep the original and sidecar files together, never overwrite a running database. Restore credentials separately or provision fresh ones in a new directory. The same backup and restore commands support journal files. **Never run monitor migration on a journal.** Fence workers and reconcile every potential effect since the snapshot with authoritative application records before resuming. A stale journal can forget completed writes. If evidence is unavailable, keep writes disabled.

## Operator checks

- Confirm private directory mode 0700 and credentials 0600. Review backups, host updates, pinned image security and access logs.
- Verify /health and /ready and require a 401 on unauthenticated /api/events. If readiness fails check free space, local locks and credential ownership. Resolve port conflicts before restarting.
- Set --days and --rate on the monitor command for local retention and request budgets. Review policy history and backups separately. Keep sensitive content out of fields and aliases.
- Audit policy activation, configure trusted human approval independently, and drill restore before relying on persistence. Maintain a separate key revocation channel. No managed failover, remote administration or multi-host journal is provided.

## Network deployment gate — closed

The supported service runs on one trusted Linux host. Verify the non-root account, pinned image, private bind mount and no published ports with docker compose config. Host networking shares the machine's network namespace. Check the bound address locally with ss -ltn. Keep proxies, tunnels, public listeners, remote ingestion and shared database volumes disabled. HTTP bearer tokens provide no transport confidentiality.

Before any network variant, require evidence for each control below in a separate authorized staging environment.

- [ ] Review a new authenticated transport design including TLS termination, peer validation, certificate rotation, firewall rules and origin validation. Never bypass the current loopback Host and Origin checks.
- [ ] Separate administration from ingestion. Require operator MFA, service identities, short-lived tenant-scoped grants, revocation, least privilege and tested offboarding.
- [ ] Independently test tenant isolation for events, policy history, audit exports, backups, alerts and recovery. Treat human workflow approvals separately from policy changes.
- [ ] Add bounded connections, request and storage quotas, timeouts, overload behavior and rate limits across processes. The current process-local budget cannot defend an internet endpoint.
- [ ] Agree on data minimization, retention including archives, encryption, incident contacts, audit integrity and deletion. Exercise recovery on representative data with an agreed recovery point and recovery time.
- [ ] Test downstream operation identifiers, reconciliation and fencing before considering multi-host dispatch. Review availability and authorization under partitions with an independent reviewer.

### Synthetic recovery exercise

Run `PYTHONPATH=src python tests/test_release_drill.py` from the checkout. It creates a private temporary directory, terminates a child after a synthetic effect, restores both database types and inspects policy, receipt and tenant boundaries. [Reference timings](../reports/release/recovery.json) exclude human investigation, snapshot transfer and unavailable-host time. Treat a missing receipt as missing even after successful reconciliation. Do not infer permission from an old approval. Never retry an unresolved write.

## Missing or replaced private storage

The Docker image and scripts/start.sh pass --require-existing. Use the same flag for a manual service restart. It requires a provisioned SQLite store in an owner-only directory, with a regular owner-only database file and no extra hard links. Only initialization should create a store. The general SDK Store constructor still supports new synthetic stores. The direct CLI without this flag retains its previous initialization behavior.

If the service refuses to start, stop every writer. Check the intended mount, ownership and available storage. Do not create empty files or run init on an existing deployment. The presence of a database without its credential file, or vice versa, requires a deliberate restore. Preserve both generations for investigation. Never switch a running process to a replacement file. Restore into a new private directory, verify the database and matching credentials separately, restart, then confirm tenant-specific policies, audit events and credentials. Rotate credentials if custody was lost. A device/inode check can detect ordinary replacements during operation. It cannot identify every stale snapshot or a malicious local administrator.

For the offline drill above, use --require-existing with recovered.db as well. Credential rotation will refuse an unavailable store. Proxy settings are bypassed by the local health checks. Validate with `PYTHONPATH=src:tests python -m unittest test_monitor test_operations`.

### Journal restore boundary

A running journal instance checks the database device and inode on each transaction. A detected replacement stops that instance. A newly constructed journal cannot identify a stale file from the path alone. Fence **all** processes before storage changes and quarantine a restored file until downstream state has been reconciled. Never use an empty database as an outage fallback. Verify each key against an independent, authoritative effect ledger including the tenant, principal and exact arguments.

A lookup exception leaves the uncertain state intact. Only an explicit boolean result with current host authority resolves it. Use None when evidence is incomplete. A definitive negative records failure without retry. A new action requires a separate host decision. If reconciliation loses authority or the record changes during lookup, investigate and inspect the persisted state again. A recovered receipt reference may be absent. Do not invent one.
