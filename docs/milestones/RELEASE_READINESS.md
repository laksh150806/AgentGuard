# Release readiness

[Decision matrix](../release/MATRIX.md) · [Owner actions](../release/RIGHTS.md) · [Verification](../../reports/release/README.md)

## Owner specification

Continue AgentGuard development with the final release preparation phase.

Repository: https://github.com/laksh150806/AgentGuard

Latest verified commit: 5aae9b7e4dad7d387b001bc41675d4156311d615

Website: https://agentguard-laksh.onrender.com

Current SDK version: 0.7.0b1

Objective: Prepare AgentGuard for a controlled external developer beta.

All eight original development milestones have implementation evidence. Do not rebuild existing functionality or unnecessarily repeat completed experiments.

Save this specification as docs/milestones/RELEASE_READINESS.md.

Current verified baseline

- 184 automated tests passed.
- 128/128 deterministic workflow scenarios passed.
- 88/88 prohibited requests blocked.
- 24/24 historical assisted benchmark replay.
- Durable execution p95 reduced from 2,570 ms to 644 ms at 100 workers.
- Replacement research dependency profile has zero advisory matches in the reviewed scan.
- Installable Python SDK verified.
- Private Docker Compose deployment verified.
- Public product website implemented.
- Local beta candidate available.

Public distribution and external enrollment remain on hold.

Phase 1 — Release blocker assessment

Inspect the latest repository state, docs/BETA.md, M8 acceptance checklist, security review, package configuration and deployment documentation.

Create a release readiness matrix containing each outstanding requirement, supporting evidence, implementation status, remaining risk and owner decisions.

Distinguish technical blockers from licensing, operational and external review requirements.

Phase 2 — Licensing and intellectual property

Review the existing repository license status, source ownership, third-party dependencies, research artifacts, model licensing and redistribution obligations.

Prepare a comparison of MIT, Apache 2.0 and AGPL 3.0 licensing options, including implications for commercial adoption and future monetization.

Recommend a suitable option with supporting rationale.

Do not select or change the project license without explicit owner approval.

Identify any third-party artifacts that must be excluded from public package distribution.

Prepare a clean release manifest.

Phase 3 — Vulnerability reporting and support

Prepare a responsible vulnerability reporting workflow.

Evaluate GitHub private vulnerability reporting and other existing free reporting mechanisms.

Document:

- Private reporting procedures.
- Vulnerability triage.
- Severity classification.
- Response responsibilities.
- Security patch procedures.
- Coordinated disclosure.
- Supported versions.
- Beta support expectations.

Do not invent support staff, response guarantees or contact addresses.

Identify any account-level configuration that requires owner action.

Phase 4 — Independent verification readiness

Prepare a reproducible review package for external security reviewers.

Include:

- Threat model.
- Trust boundaries.
- Architecture diagrams.
- Security guarantees and limitations.
- Frozen evaluation fixtures.
- Automated regression commands.
- Dependency inventories.
- Package checksums.
- Deployment assumptions.
- Known unresolved risks.

Run an additional internal defensive review of authorization, tenant isolation, data handling, receipt integrity and failure recovery using synthetic environments.

Clearly label this as first-party verification. Do not claim independent external auditing or certification.

Phase 5 — Disaster recovery verification

Conduct controlled local recovery exercises using synthetic data.

Verify:

- Database backup and restoration.
- Interrupted workflow recovery.
- Durable idempotency after restart.
- Pending execution reconciliation.
- Policy history restoration.
- Credential rotation.
- Monitoring service recovery.
- Safe handling of unavailable storage.
- Preservation of authorization boundaries.

Measure actual recovery times.

Document recovery procedures and unresolved limitations.

Never automatically retry an uncertain write.

Phase 6 — Deployment readiness

Review the self-hosted deployment architecture against documented requirements for transport security, authentication, scoped credentials, tenant isolation, retention, backup and abuse controls.

Provide a secure local deployment configuration and a documented network deployment checklist.

Keep private monitoring restricted to trusted environments.

Do not expose private administrative or telemetry endpoints publicly.

Do not purchase infrastructure.

If distributed or network deployment cannot be safely verified using existing resources, explicitly retain the single-host deployment restriction.

Phase 7 — Release candidate packaging

Prepare a release candidate suitable for owner review.

Verify:

- Wheel and source distribution builds.
- Clean environment installation.
- Supported Python versions.
- Public API imports.
- Framework adapters.
- Package metadata.
- Dependency isolation.
- Software bill of materials.
- Artifact checksums.
- Release notes.
- Upgrade instructions.

Prepare the proposed GitHub release and PyPI publication instructions without actually publishing.

Do not create a public release, upload packages or change licensing without explicit owner approval.

Phase 8 — Developer onboarding verification

Test the complete onboarding process from a clean environment.

A new developer should be able to:

1. Install AgentGuard.
2. Register a synthetic tool.
3. Configure a policy.
4. Execute an authorized workflow.
5. Observe a denied workflow.
6. Inspect execution receipts.
7. Start local monitoring.
8. Review audit events.

Measure actual setup time.

Fix documentation inconsistencies and unnecessary setup complexity.

Provide a minimal runnable example requiring no paid API keys.

Phase 9 — Product presentation and launch materials

Review and improve the existing AgentGuard website without unnecessary redesign.

Ensure the homepage clearly explains:

- What AgentGuard does.
- Who it is intended for.
- How its enforcement architecture works.
- How developers integrate it.
- Verified benchmark results.
- Supported deployment environments.
- Current beta restrictions.
- Security limitations.

Prepare the following launch materials as drafts:

- GitHub release announcement.
- LinkedIn announcement.
- Developer community introduction.
- Product overview.
- Technical demonstration script.
- Beta invitation.
- Frequently asked questions.

Do not publish announcements, send outreach messages or enroll users.

Avoid fabricated customer claims, certifications and exaggerated security guarantees.

Phase 10 — Zero-cost adoption strategy

Prepare a practical initial developer adoption strategy using existing free channels.

Identify relevant developer communities, open-source ecosystems and potential integration opportunities.

Develop a staged plan covering:

- Controlled synthetic evaluation.
- Initial developer feedback.
- Documentation improvements.
- External security review.
- Approved public beta.
- Community growth.
- Future commercial opportunities.

Do not collect personal contact information unnecessarily or conduct automated outreach.

Phase 11 — Final verification

Run all existing and new automated tests.

Preserve the historical 24/24 assisted benchmark and repeat the existing deterministic evaluation where appropriate.

Verify package installation, recovery procedures, monitoring, documentation and website functionality.

Report actual results and remaining failures.

Update PROJECT_STATUS.md, README, docs/BETA.md and the release readiness checklist.

Push verified progress incrementally.

Strict requirements

- Zero additional monetary expenditure.
- No paid APIs, hosting or infrastructure.
- No unnecessary model downloads.
- No real financial transactions.
- Synthetic records and authorized environments only.
- No external security targeting.
- No weakening of security enforcement.
- No fabricated results.
- No unsupported production-readiness claims.
- No public release without approval.
- No license changes without approval.
- No external user enrollment without approval.
- Preserve all historical evidence.

Final deliverables

1. Complete release readiness assessment.
2. Licensing recommendation and owner decision requirements.
3. Vulnerability reporting setup instructions.
4. Reproducible security review package.
5. Disaster recovery verification results.
6. Secure deployment checklist.
7. Verified release candidate artifacts.
8. Developer onboarding results.
9. Launch announcement drafts.
10. Zero-cost adoption strategy.
11. Updated test results and GitHub commits.
12. Explicit list of remaining release blockers.
13. Evidence-based go/no-go recommendation.

Complete all independently actionable work. Where owner approval or external verification is required, prepare everything necessary and clearly identify the remaining decision.

Do not mark unresolved release gates as completed.

Start implementation immediately and push verified progress throughout the session.

## Evidence checklist

- [x] 1. Baseline and open-gate assessment in the [matrix](../release/MATRIX.md).
- [x] 2. [Rights review and options](../release/RIGHTS.md) and archive manifest prepared.
- [x] 3. [Disclosure and support workflow](../../SECURITY.md) documented.
- [x] 4. [Review handoff](../release/REVIEW.md), diagrams and additional first-party checks.
- [x] 5. Timed [synthetic disaster recovery](../../reports/release/recovery.json).
- [x] 6. [Local configuration and network exclusions](../DEPLOY.md) reviewed.
- [x] 7. Private archives verified and [proposed release procedure](../release/PUBLICATION.md) prepared.
- [x] 8. Measured [monitored onboarding](../../reports/release/onboarding.json).
- [x] 9. Product copy updated. Seven launch drafts prepared privately, excluded from Git.
- [x] 10. [Zero-cost adoption sequence](../release/ADOPTION.md) documented.
- [x] 11. [First-party verification](../../reports/release/README.md) and release status recorded.
- [ ] Owner confirms source rights, notices and approved license or limited reviewer terms.
- [x] GitHub private vulnerability reporting enabled and confirmed in settings and via API.
- [ ] Owner approves responders and support responsibilities and verifies private delivery and handoff.
- [ ] Authorized third-party review completed and findings resolved or explicitly dispositioned.
- [ ] Owner approves beta scope, feedback handling, participant access and exact candidate hashes.
- [ ] Separate GitHub and PyPI publication decisions. No public distribution authorized.
- [ ] Network or multi-host service review. Outside current beta scope.
