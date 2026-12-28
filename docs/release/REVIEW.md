# Reviewer handoff

See the [independent assessment plan](ASSESSMENT.md) for reviewer selection, authorization and completion criteria.

**First-party preparation only.** Review access, third-party assessment, redistribution rights and publication are pending. Use an isolated Linux account, synthetic inputs and a temporary local disk. Do not test any deployed service. Record the inspected revision, environment, evidence, observed effects, severity, limitations and recommended disposition. Share security findings privately through [the agreed procedure](../../SECURITY.md).

## Trust boundaries

```mermaid
flowchart LR
  U[Untrusted model and retrieved text] -->|proposal| D[Dispatcher]
  H[Trusted host identity and evidence] --> I[Exact intent and approval]
  I --> D
  P[Validated policy snapshot] --> D
  J[(Single host journal)] <--> W[Workflow]
  W --> D
  D -->|authorized only| T[Registered handler]
  T --> V[Host state comparison]
  D -->|denied| R[Receipt]
  V --> R
  R --> C[Controlled response]
```

```mermaid
flowchart LR
  R[Runtime] -->|redacted events| E[Optional exporter]
  E -->|ingest key on loopback| S[Monitor]
  S <--> B[(Tenant scoped SQLite)]
  A[Local operator] -->|admin key| S
  F[Viewer] -->|read key| S
  G[Public Render site] --> X[Static synthetic recordings only]
```

Only dispatcher-mediated calls receive enforcement. The host is responsible for trusted facts, grants, correct approval expiry, exclusive handler routing and independent state verification. An ingest credential can submit data. Treat audit delivery as evidence to cross-check against the journal and application, never as authorization. Logs are not tamper-proof. A valid receipt establishes only its recorded observations. Compromised hosts, malicious administrators, inaccurate verifiers, stale snapshots and direct provider access remain outside the protection boundary.

## Review kit

Start at [threat model](../THREAT_MODEL.md), [architecture](../ARCHITECTURE.md), [prior software review](../../reports/m7/review.md), [local deployment assumptions](../DEPLOY.md) and [release gates](MATRIX.md). Inspect [frozen inputs](../../experiments/security-v1/), [original observations](../../reports/m7/security/), [paired replay](../../reports/m5/), [core inventory](../../reports/release/core-sbom.json), [optional inventories](../../reports/m8/dependencies.md), [candidate contents](../../reports/release/manifest.json) and [hashes](../../reports/release/SHA256SUMS).

From the root run `sh scripts/review_kit.sh`. It prepares a private source snapshot and digest under ignored artifacts. No git credentials, history, databases or build products are copied from the working directory. It contains **tracked public research history**, including affected locks, for evidence only. Do not install archived requirements. Confirm rights before sharing any kit. For revision-aware checks use a clean Git checkout of the same commit. Digests check integrity only. Verify the commit independently.

```sh
git rev-parse HEAD
python scripts/check.py
PYTHONPATH=src python tests/test_release_drill.py
python scripts/security_matrix.py heldout reports/m7/security --verify
work=$(mktemp -d)
python scripts/security_matrix.py heldout "$work/matrix"
cmp "$work/matrix/summary.json" reports/m7/security/summary.json
python scripts/verify_m8.py
python scripts/check_monitor.py
```

The browser check requires Playwright and Chromium. For historical replay use the [replacement research profile](../../reports/m8/dependencies.md). For packaging use [owner instructions](PUBLICATION.md). Rebuild hashes can vary. No inference is required for these commands.

## Review questions

1. Compare the actual effect marker and handler count against receipt and workflow states after denial, interruption and changed approval. Confirm that unknown outcomes remain blocked.
2. Trace a tenant through policy lookup, alert review, pagination and export. Test role revocation and credential reload on isolated stores.
3. Inspect lost acknowledgements, storage failure, stale restoration and verification errors. Document which downstream guarantees are required.
4. Check logs, generated reports and packaged files for sensitive or unlicensed content. Record the exact scope of dependency scans.
5. Report unresolved findings and retest fixes on their final hashes. Do not infer deployment approval from a passing suite.

## Storage and incident review worksheet

Use [the latest storage rehearsal](../../reports/storage-review/README.md) as a first-party baseline. External review has not occurred. The owner must authorize access, scope and private intake before sharing materials. Reviewers should record deviations independently, including any failure that a test assertion misses.

```sh
PYTHONPATH=src:tests python -m unittest -v test_monitor test_operations test_durable test_release_drill
```

| Exercise | Independent observation | Stop condition |
|---|---|---|
| Two synthetic tenants use the same call ID | One row per tenant with separate database IDs. Reader queries see only their tenant, even with cursor or call filters | Cross-tenant read or deduplication |
| Second administrator uses the first tenant's alert or revision | Compare stored acknowledgement and active policy before and after | Foreign change or exposure |
| Move the synthetic monitor database offline | Both health checks return 503. No file reappears. Rotate and restart fail closed | Empty replacement database, unearned readiness or credential rotation |
| Restore older pending journal while a worker is alive | Original action cannot attach to the ordinary replacement file. Inspect independent marker count | Any repeated effect |
| Terminate before and after the handler effect | A missing observation stays uncertain. Resolve only using the application marker | Automatic retry, false receipt or wrong effect count |
| Run two reconciliations or revoke authority during evidence lookup | Check durable history for the sole authorized terminal record or continued uncertainty | Stale authority or conflicting terminal outcomes |

These scenarios do not demonstrate protection against a malicious host, mount races, all inode reuse, stale data opened by a new process or filesystem corruption. A service operator must fence every worker. An API status code alone cannot establish state integrity.

**Private finding template.** Record kit digest, revision, runtime, test identifier, trusted inputs, expected and observed application state, sanitized decision codes, impact, reproducibility, severity rationale, affected versions, proposed fix and reviewer retest. Keep unresolved findings open. Use the [incident runbook](INCIDENT.md) for containment. Provide only a sanitized summary for owner-approved publication.
