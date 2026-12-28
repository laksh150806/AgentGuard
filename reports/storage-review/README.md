# Private storage and response rehearsal

**Owner-only synthetic evaluation. Hold external review access, enrollment and distribution.** No license was applied. This first-party run follows a26efe5. The current SDK runtime is at ba48088. The private 0.7.0b1 rebuild is identified by [checksums](SHA256SUMS) and [archive contents](manifest.json). Do not substitute earlier identically named builds.

## Results

| Check | Outcome |
|---|---|
| Core suite | 180 passed separately on Linux CPython 3.11, 3.12 and 3.13 |
| Optional research suite | 21 passed on CPython 3.12. Total 201 unique automated tests, 13 added |
| Tenant isolation | Two tenants ingested the same call ID independently. Filters, cursors and duplicate handling respected tenant scope. Cross-tenant acknowledgement, activation and rollback failed without changing stored state |
| Operation recovery | Active journal refused ordinary file replacement. Concurrent reconciliation admitted one resolver. Revocation during lookup prevented resolution. A simulated pre-effect process exit and confirmed negative result did not cause retry. Unavailable or ambiguous evidence left the operation blocked |
| Deployment | Native health behavior and non-root Compose tested on loopback. Missing store refused startup. Removing a live synthetic store yielded 503 for both health and readiness without recreation. Offline restore and restart returned both checks to 200 |
| Historical evidence | Replayed 72 clean rows and 29 archived utility results. M5 host-assisted utility reproduced 24/24. No fresh inference |
| Deterministic cases | Fresh run matched the frozen M7 summary byte for byte. 128/128 assisted, 120/128 policy, 88/88 prohibited proposals stopped in both protected modes |
| Console | Local Chromium checks passed at 360, 390 and 1280 px including policy and alert controls |
| Packaging | Independent temporary installs from wheel and source distribution. Verified RECORD digests, archive file inventory, package metadata, typing marker and imports. Previous owner-review artifacts still match their old hashes |
| Adapters | Python, generic, Ollama protocol fixture, LangChain, LangGraph and Agents SDK each accepted the authorized synthetic action and denied the mismatch. No network inference |
| Onboarding | Wheel walkthrough checked on all three Python minors. [Timed local runs](onboarding.json) took 8.67 s from checkout and 5.29 s from a wheel, including venv setup. Both observed one verified write, one denial and four events. Excludes download, reading and human setup time |

## Failures and limits

The first 3.13 run failed during restoration. Background pruning could create an empty file at a missing database path. Every Store now binds to its original file after bootstrap and uses SQLite read/write mode without creation on subsequent access. A regression covers pruning, readiness and health during absence. All three interpreter suites passed after correction. File checks do not detect every stale snapshot, file identity reuse or interference by privileged users. Fence writers and reconcile downstream effects before restarting.

Concurrent container and archive preparation exhausted local disk during a source install and a Docker start. After reclaiming obsolete test image space, separate reruns passed. These drills do not establish recovery from every disk fault or multi-host safety.

GitHub's settings read returned disabled. The enable request returned HTTP 403, “Resource not accessible by integration”, with Administration write required. The browser fallback was unavailable. No report was submitted, no delivery verified and no notification recipient assumed. Follow the [administrator procedure](../../docs/release/INCIDENT.md). [Remaining gates](../../docs/release/MATRIX.md).

## Reproduce from the corresponding checkout

Use [isolated research setup](../m8/dependencies.md), [deployment drill](../../docs/DEPLOY.md), [review worksheet](../../docs/release/REVIEW.md) and [separate build paths](../../docs/release/PUBLICATION.md). The [core SBOM](core-sbom.json) contains the SDK alone. No new dependency or provenance audit is claimed.

```sh
python scripts/check.py
PYTHONPATH=src:tests python -m unittest discover -s tests_optional -v
python scripts/verify_history.py
python scripts/verify_m5.py
python scripts/check_monitor.py
python scripts/verify_m8.py
python scripts/security_dashboard.py
python scripts/workflow_dashboard.py
git diff --exit-code a26efe5 HEAD -- reports ':!reports/storage-review'
```

Original private builds reside under dist/storage-review. Verify them from that directory with `sha256sum -c ../../reports/storage-review/SHA256SUMS`. Rebuild timestamps can change hashes. No external package distribution is authorized.
