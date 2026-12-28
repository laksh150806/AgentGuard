# Release decisions

[0.7.0b2 release checklist](B2.md) · [Operating agreement](OPERATIONS.md) · [Privacy notice](../../PRIVACY.md). [Scope](../milestones/RELEASE_READINESS.md) · [M8](../milestones/M8.md) · [First-party security review](../../reports/m7/review.md). Recheck each gate on the exact proposed revision.

| Category and requirement | Evidence and status | Residual risk and decision |
|---|---|---|
| Technical · local enforcement and regression | [201 tests and replication](../../reports/storage-review/README.md) passed locally | Host controls facts and verifiers. Restrict to synthetic records |
| Technical · dependencies | [Inventory](../../reports/m8/dependencies.md) reviewed snapshot | New resolutions may drift. Refresh before approval |
| Technical · persistence and recovery | [Restore, file loss and reconciliation checks](../../reports/storage-review/README.md) | Stale snapshots lose keys. Application operator must fence and reconcile |
| Technical · transport and scaling | Loopback HTTP, no remote validation | Block network service and shared disks |
| Rights · licensing authority | APPLIED. Owner authorized [Apache-2.0](../../LICENSE) for original contributions | Based on owner confirmation. No independent legal certification |
| Rights · redistribution | [NOTICE](../../NOTICE) and both archives checked for b2 | Third-party materials retain their own terms. Review additional bundled materials separately |
| Operations · private reporting setting | VERIFIED. Owner checked the settings and GitHub API returned enabled=true | [Private reporting instructions](../../SECURITY.md). Recheck after configuration changes |
| Operations · assignments | APPROVED. [Laksh Nagori is active](INCIDENT.md) at 10:00 IST on working days | Backup unassigned. Obtain consent, separate approval, access verification and a handoff test |
| Operations · local alert delivery | PASS. [Isolated HTTP drill](../../reports/operations/notification-drill.json) | Automated roles only. Viewer acknowledgement rejected and administrator acknowledgement persisted |
| Operations · GitHub notifications | OPEN. Subscription and notifications APIs returned 403. Browser unavailable. Delivery unverified | Confirm watch and email settings, legitimate private notification receipt, reply and handoff |
| Operations · support and privacy | APPROVED. [Support and exit](OPERATIONS.md), [privacy, telemetry, retention and deletion](../../PRIVACY.md) | Verify coverage and disposal dates before any cohort |
| External · independent review | OPEN. [Zero-cost plan](ASSESSMENT.md) and [review checklist](CHECKLIST.md) prepared. [Brief and verified channels](BRIEF.md) and [unsent request](B2.md) ready. No outreach. First-party results only | Authorize limited review access separately, obtain findings and verify remediation before enrollment |
| Release · artifacts and documentation | [Licensed b2 candidate](../../reports/rights-b2/README.md) verified | Pinned to 985a977. Operational docs in main differ from the frozen sdist. Rebuild with fresh evidence if including updates |
| Owner · invitations and publishing | OPEN. [Channel checklists](B2.md) ready. No approvals | Separate decisions for review access, external enrollment, GitHub release and PyPI |
