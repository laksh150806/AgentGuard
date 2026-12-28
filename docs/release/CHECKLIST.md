# Independent assessment worksheet

**Draft scope for approval.** Review only a frozen AgentGuard checkout in an isolated local Linux environment with fictional data. No hosted endpoints, real users, production credentials, external probes, model downloads or paid services. No access or publication permission is granted. The reviewer must be independent of the implementation and its tests. Use [the assessment plan](ASSESSMENT.md) for conflict checks and [the review guide](REVIEW.md) for architecture and expected invariants.

## Before sharing

- [ ] Owner confirms legal authority, review scope, permitted files, confidentiality, secure reporting route and retention period. Remove uncleared materials and regenerate the manifest if scope changes.
- [ ] Reviewer confirms independence, voluntary zero-fee participation and the agreed deletion date. No administrator access needed.
- [ ] Verify the agreed revision through a separate trusted channel. Check the archive and revision file against SHA256SUMS. Hashes alone do not authenticate the source.
- [ ] Record Python version, operating system, exact input hashes and expected effects before comparing results. Stop on any unexpected personal data or out-of-scope access.

## Offline reproduction

From the generated kit directory on Linux with Python 3.12 and Git installed, run the following in a fresh directory. No package installation or service credentials are needed for this subset.

```sh
sha256sum -c SHA256SUMS
tar -xzf source.tar.gz
cd AgentGuard
python3 scripts/check.py
PYTHONPATH=src:tests python3 -m unittest test_operations test_monitor test_durable test_release_drill
python3 scripts/notification_drill.py
python3 scripts/security_matrix.py heldout reports/m7/security --verify
python3 scripts/verify_m8.py
```

The focused tests overlap the core suite. The alert drill does not contact GitHub. The recorded matrix command verifies saved rows. For fresh deterministic execution use a clean Git checkout at REVISION and the [reproduction commands](REVIEW.md#review-kit). The research replay needs the isolated [replacement profile](../../reports/m8/dependencies.md). Do not install archived vulnerable locks. Mark any unavailable checks as skipped.

## Independent observations

For each item record pass, fail or skipped with the reason and minimal sanitized evidence. Compare the actual store with the policy, request, receipt and displayed outcome. Do not rely on the test summary alone.

- [ ] Verify that missing authority, mismatched arguments and revoked approvals produce no protected effect.
- [ ] Compare tenant-scoped events, alert evidence, acknowledgements, filters and policy revisions under different roles.
- [ ] Inspect actual handler count and outcome before and after interruption, concurrent reconciliation, missing storage and restoration.
- [ ] Confirm private parameters and keys stay out of exported events. Check that uncertain effects receive no unsupported confirmation.
- [ ] Identify untested assumptions about trusted host code, single-host persistence, stale snapshots and application evidence.

## Return and closure

- [ ] Privately report revision, methods, scope, limitations, severity, observed differences, reproduction and suggested mitigations. Use [the agreed intake procedure](../../SECURITY.md).
- [ ] Owner tracks disposition and independent retests against final hashes. Keep enrollment blocked on unresolved critical or high findings and unreviewed required areas.
- [ ] Confirm private material deletion. No public disclosure or endorsement without separate approval.
