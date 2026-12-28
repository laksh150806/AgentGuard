# Release decisions

Storage rehearsal following a26efe5. [Scope](../milestones/RELEASE_READINESS.md) · [M8](../milestones/M8.md) · [First-party security review](../../reports/m7/review.md). Recheck each gate on the exact proposed revision.

| Category and requirement | Evidence and status | Residual risk and decision |
|---|---|---|
| Technical · local enforcement and regression | [201 tests and replication](../../reports/storage-review/README.md) passed locally | Host controls facts and verifiers. Restrict to synthetic records |
| Technical · dependencies | [Inventory](../../reports/m8/dependencies.md) reviewed snapshot | New resolutions may drift. Refresh before approval |
| Technical · persistence and recovery | [Restore, file loss and reconciliation checks](../../reports/storage-review/README.md) | Stale snapshots lose keys. Application operator must fence and reconcile |
| Technical · transport and scaling | Loopback HTTP, no remote validation | Block network service and shared disks |
| Rights · licensing authority | OPEN. Apache 2.0 selected, no grant applied | Resolve legal authority before adding license text, notices or package license metadata |
| Rights · redistribution | OPEN. [SBOM review](../../reports/m8/dependencies.md) | Confirm notices, provenance and artifact contents before sharing |
| Operations · private reporting setting | VERIFIED. Owner checked the settings and GitHub API returned enabled=true | [Private reporting instructions](../../SECURITY.md). Recheck after configuration changes |
| Operations · responders and delivery | OPEN. [Proposed assignments and notification drill](INCIDENT.md) | Owner must approve coverage, obtain consent and verify private receipt, reply and backup handoff |
| Operations · support and privacy | OPEN. [Private rehearsal](ONBOARDING.md) and [response procedure](INCIDENT.md) prepared | Owner must accept support scope, retention, offboarding and escalation duties |
| External · independent review | OPEN. [Zero-cost plan](ASSESSMENT.md) and [review worksheet](REVIEW.md) prepared. First-party results only | Authorize limited review access separately, obtain findings and verify remediation before enrollment |
| Release · artifacts and documentation | [Private storage build verified](../../reports/storage-review/manifest.json) | Rebuild after any metadata changes and sign off exact hashes |
| Owner · invitations and publishing | OPEN. No approvals | Separate decisions for review access, external enrollment, GitHub release and PyPI |
