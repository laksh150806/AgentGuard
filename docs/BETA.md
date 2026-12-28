# Controlled evaluation policy

**Go for owner-operated, synthetic evaluation on one trusted Linux host. No-go for public distribution, outside enrollment, private customer data or production effects.** This gate does not grant permission to publish, recruit or send outreach.

## Data and responsibilities

The public site contains static synthetic traces. Hosting providers may receive ordinary web requests. No private event ingestion is deployed there. GitHub issues are public and associated with the submitter's account. Use the [feedback form](https://github.com/laksh150806/AgentGuard/issues/new/choose) for sanitized observations only.

The self-hosting operator controls identity, access, logs, backups, approvals, audit retention and deletion. Restrict filesystem access and encrypt the device and backup media. Event envelopes contain correlation identifiers, aliases, decisions, timing and result codes. Do not encode personal information in identifiers. Prompts, credentials and raw tool output do not belong in telemetry. Treat private receipts, reviewed policies, exports and application snapshots as sensitive.

Events and alerts default to a 30-day window. Cleanup runs during database activity. It does not erase backups, policy history, administrative records or durable keys. Define separate retention for these records. Removing a key prematurely can enable a duplicate. Archive or retire only after fencing workers and resolving pending effects. Protect or destroy old snapshots according to local requirements.

## Acceptance

- [x] Local SDK installation, synthetic examples and optional adapter checks.
- [x] Authenticated loopback monitoring, tenant scoping, rotation, backup and non-overwriting restore checks.
- [x] Separate archived dependencies, reviewed inventories and repeatable local regression commands.
- [x] Recorded site with explicit limits and a structured feedback template.
- [x] Apache-2.0 applied to original contributions with owner authorization.
- [ ] Review exact release hashes and redistribution scope before official publication.
- [x] GitHub private vulnerability reporting enabled and confirmed in settings and via API.
- [x] Primary responder and privacy, telemetry, retention, deletion and support policies approved.
- [ ] Verify notification delivery, obtain backup consent and approval, and test handoff.
- [ ] Independent security review, application-specific reconciliation and disaster recovery exercise before consequential use.
- [ ] Before network deployment review transport security, identity, tenant isolation, abuse controls, persistent infrastructure and capacity under representative workloads.

The SDK cannot contain compromised host code or tools invoked outside its dispatcher. Remote administration, active-active writers, automatic retry of uncertain writes, guaranteed delivery and general verification of generated prose are unsupported.

## Release preparation update

[Review matrix](release/MATRIX.md) · [Security review handoff](release/REVIEW.md) · [Rehearsal results](../reports/release/README.md). The owner-review archives remain private under dist/owner-review. The retained 0.7.0b1 identifier belongs to an unpublished build. Verify exact hashes because earlier private builds have different contents. No change in external enrollment or distribution permissions.


## Storage hardening rehearsal

[Owner-only onboarding](release/ONBOARDING.md) · [Incident response](release/INCIDENT.md). Keep new private rehearsals separate from the previous owner-review artifacts. Current scripts and container expect a provisioned, private database. A missing or replaced file requires operator review. External enrollment remains closed.
