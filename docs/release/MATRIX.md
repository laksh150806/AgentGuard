# Release decisions

Baseline 5aae9b7. [Scope](../milestones/RELEASE_READINESS.md) · [M8](../milestones/M8.md) · [First-party security review](../../reports/m7/review.md). Recheck each gate on the exact proposed revision.

| Category and requirement | Evidence and status | Residual risk and decision |
|---|---|---|
| Technical · local enforcement and regression | [188 tests and replication](../../reports/release/README.md) passed locally | Host controls facts and verifiers. Restrict to synthetic records |
| Technical · dependencies | [Inventory](../../reports/m8/dependencies.md) reviewed snapshot | New resolutions may drift. Refresh before approval |
| Technical · persistence and recovery | [Local restore drill passed](../../reports/release/recovery.json) | Stale snapshots lose keys. Application operator must fence and reconcile |
| Technical · transport and scaling | Loopback HTTP, no remote validation | Block network service and shared disks |
| Rights · ownership and package license | OPEN. Public repository has no grant covering SDK distribution | Owner must establish contributor authority and approve terms |
| Rights · redistribution | OPEN. [SBOM review](../../reports/m8/dependencies.md) | Confirm notices, provenance and artifact contents before sharing |
| Operations · private intake | OPEN. GitHub private vulnerability reporting disabled | Admin must enable, test and assign incident owner |
| Operations · support and privacy | OPEN. [Beta scope](../BETA.md) drafted | Owner must accept support limits, retention and exit process |
| External · independent review | OPEN. Only internal testing | Obtain authorized review and disposition of findings before enrollment |
| Release · artifacts and documentation | [Private archives verified](../../reports/release/manifest.json) | Rebuild after any metadata changes and sign off exact hashes |
| Owner · invitations and publishing | OPEN. No approvals | Separate decisions for review access, external enrollment, GitHub release and PyPI |
