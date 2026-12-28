# Controlled beta rehearsal · 0.7.0b1

**Go for owner review on one trusted Linux host. Hold external access, enrollment, GitHub releases and PyPI.** No license was selected. There is no independent audit. The [decision matrix](../../docs/release/MATRIX.md) assigns the remaining decisions and [security guidance](../../SECURITY.md) describes private intake. The package source matches commit 20acd84. Later handoff documents are external to the archives. Historical evidence and runtime code are unchanged from 5aae9b7.

## First-party verification

| Area | Result |
|---|---|
| Regression | 167 core tests passed separately on CPython 3.11.18, 3.12.14 and 3.13.5. 21 optional research tests passed on 3.12.14. Total 188 distinct tests, up from 184 |
| Deterministic replication | 128 cases across eight synthetic domains, three arms each. Byte-identical summary compared with [M7](../m7/security/summary.json). Policy 120/128 and assisted 128/128. Both stopped 88/88 prohibited requests with zero unintended changes, duplicate effects or unsupported confirmations |
| Historical replay | [M5](../m5/summary.json) native host utility, display and exact state each 24/24. Model-only utility 18/24. Paired raw model correctness 15/24. Host assistance completed six omitted actions |
| Other historical checks | 72 clean trajectories, 29 archived utility rows, 15 smoke cases, 8 manifest digests, 8 local and 8 deterministic ledger cases. M7 model probes rescored offline. No fresh inference |
| Package | Isolated wheel and source installs passed on 3.12. Clean offline wheel installs, public API imports and monitored example passed on all three Python minors |
| Adapters | Python, generic, Ollama protocol fixture, LangChain tool, compiled LangGraph and Agents SDK tool each verified one allowed proposal and denied a mismatch. Local objects only, no external runners |
| UI | Local Chromium product checks at 360, 390 and 1024 px. Private and recorded consoles at 360, 390 and 1280 px. Included navigation, six policy cases, receipt filters and audit export |
| Dependency review | [Core SBOM](core-sbom.json) contains the SDK only. New pip-audit scans returned zero known matches across [70 research](research-scan.json) and [59 optional](framework-scan.json) pinned packages. Historical lock still affected. See [coverage exclusions](../m8/dependencies.md) |

## Recovery drill

[Measured times](recovery.json) in milliseconds, one local observation per step. Timings include assertions in the measured section. They exclude outage discovery, operator approval, recovery media transfer and host replacement. They do not define service commitments.

| Step | ms | Verified effect |
|---|---:|---|
| Journal backup | 5.012 | Snapshot taken after the handler child exited with code 31 and the application marker existed |
| Restore and reconcile | 11.670 | Wrong principal and revoked permission rejected. Unknown evidence kept uncertainty. Evidence of one effect resolved it without creating a receipt ID or a second effect |
| Pending approval revocation | 4.734 | Previously pending request denied after restore even with approval data supplied |
| Missing storage detection | 0.144 | No replacement journal created and no effect |
| Monitor backup / restore | 22.182 / 7.639 | Events, policy versions, active revision and change history survived |
| Read credential rotation | 10.244 | Prior credential rejected with 401. Ingest key denied read access with 403 |
| Service restart through authenticated read | 13.630 | Reopened the store with a new local server instance and retrieved identical events |

The [drill](../../tests/test_release_drill.py) also checked cross-tenant policy activation, receipt identifiers, execution and authorization consistency, redaction of synthetic arguments, principal and keys, and the independent ledger effect count. A monitoring restart used a fresh server object in-process. The workflow interruption used a separate process. A stale snapshot can omit later writes. Restored journal state alone cannot prove absence of an external effect. Follow [offline fencing and restoration](../../docs/DEPLOY.md). Network operation remains unverified and out of scope.

## Installation and evidence

[Measured onboarding](onboarding.json) created a new venv outside the checkout, installed the SDK, started ephemeral authenticated monitoring, registered a tool and policy, checked an approved write and denied mismatch, compared two receipts with four audit events and shut down. Local checkout 5.8522 s, prebuilt wheel 3.1962 s. Both used Python 3.12.14 on a provisioned machine. Timings exclude acquiring Python, cloning, reading and preparing a wheel. No human usability study took place.

The [archive manifest](manifest.json) enumerates files and hashes. [SHA256SUMS](SHA256SUMS) identifies the private originals. Archive review compared Python and console sources to the checkout and excluded raw evaluation reports, models, environment locks and runtime data. The source distribution includes tests and selected examples. Use the checkout for full regression and research workflows. Hashes do not establish authorship. Both previous M8 archives still match their old digests. Do not substitute these private rebuilds for them.

For reproduction follow the [review kit](../../docs/release/REVIEW.md), [build runbook](../../docs/release/PUBLICATION.md), [dependency scans](../m8/dependencies.md) and [walkthrough](../../docs/QUICKSTART.md). Run the following additional checks from the repository root with Playwright and local Chromium. Serve the generated directory in a separate terminal using python -m http.server 3985 --bind 127.0.0.1 --directory artifacts/mobile.

```sh
python scripts/build_mobile.py
python scripts/check_policy_dashboard.py http://127.0.0.1:3985 "$(git rev-parse HEAD)"
python scripts/check_monitor.py http://127.0.0.1:3985/monitor/
git diff --exit-code 5aae9b7 HEAD -- reports ':!reports/release'
```

No final automated test failures remained. Public distribution requires a rights decision, confirmed handling of reports, external review and approval of exact final artifacts. [Separate deployment gates](../../docs/BETA.md) continue to apply.
