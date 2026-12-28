# Private incident and disclosure runbook

**Reporting enabled. Operational coverage awaits owner approval and a delivery test.** The owner verified the setting visually and GitHub's API returned true. No test report was submitted. Follow [SECURITY.md](../../SECURITY.md) to report a concern. Keep private records outside this repository.

## Proposed designations for approval

| Role | Proposed assignment | Responsibility |
|---|---|---|
| Primary responder | Laksh Nagori, proposed only. Explicit approval pending | Check advisories, acknowledge reports, classify severity and coordinate containment |
| Backup responder | Unassigned until an eligible maintainer consents and the owner approves | Check independently, take unattended cases and confirm handoffs |
| Fix reviewer | Unassigned. Select a qualified person separate from the fix author | Verify fixes and residual risk privately on synthetic fixtures |
| Disclosure decision | Repository owner | Approve communications, timing and any separate release decision |

Do not grant broad repository privileges solely for notifications. If no suitable backup is available, record that gap and keep enrollment on hold.

**Private approval record.** Record primary and backup handles, consent, verified access, private fallback route, review cadence, time zone, handoff threshold, absence coverage, alternate reviewer, decision date and next review. Keep addresses and private report links out of Git. Assignments require acceptance and owner approval.

## Proposed notification and handoff workflow

1. Recheck with `gh api repos/laksh150806/AgentGuard/private-vulnerability-reporting --jq .enabled`. If false, notify the administrator and verify a private alternative before relying on intake.
2. Each eligible administrator or security manager enables repository notifications and chooses **Watch → Custom → Security alerts** or **All Activity**. For email, enable **Notifications → Subscriptions → Watching → Email** in personal settings. Subscribing does not grant private advisory access. See [GitHub notification requirements](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository).
3. Proposed internal checks are 10:00 IST each working day for the primary and 14:00 IST for the backup. Check the private advisory queue even without a notification. Escalate suspected critical or high impact to the owner immediately on discovery. These checkpoints are not a public SLA.
4. The primary records ownership privately. If unavailable or the case is unclaimed at the backup check, the backup takes ownership and alerts the owner through the agreed private route using only the case identifier. Confirm transfer before relinquishing responsibility. Pause affected evaluation during coverage gaps.
5. Verify delivery only with an authorized, legitimate private notification. Do not invent a vulnerability or create a public issue, advisory or mention as a test. On the next genuine report, confirm delivery privately, verify access, acknowledge receipt and record the reply. After a backup consents, verify coverage through a confidential handoff. Preserve the open status if any step is unobserved.
6. Record the route, UTC timestamps, result per recipient, corrective actions and sign-off privately. Repeat after role or notification changes and before enrollment. Missed delivery leaves the gate open.

### Approval and verification record

The owner may approve the primary role independently of the backup. Record the following privately. No designation follows from repository ownership, a commit or this proposal.

- Primary decision by Laksh Nagori — approve, revise or decline. Record date, availability, daily queue check, approved escalation route and authority to pause evaluation.
- Backup — leave blank pending consent. Record acceptance and owner approval before granting duties. Until then the primary must flag absence and suspend affected evaluation during gaps. Do not assume someone covers the second checkpoint.
- Delivery settings — on the [repository](https://github.com/laksh150806/AgentGuard), keep existing subscriptions and verify Security alerts or All Activity. Reopen the menu to check persistence. Verify the chosen route under [personal notification settings](https://github.com/settings/notifications). Email for watched projects can affect other repositories. Keep the selected address private.
- Delivery observation — record the time a genuine report reached GitHub and any approved email route, who acknowledged it, who confirmed the handoff and what remains unverified. No personal contact data in Git.

### Completed local exercise

Run `python scripts/notification_drill.py` from the checkout. It uses an ephemeral synthetic tenant, automated role credentials and loopback HTTP. The [recorded observation](../../reports/operations/notification-drill.json) covers the application's own alert feed, read-only access, acknowledgement and restart. The observed interval ends at the first immediate API read. It excludes dashboard polling and human response. GitHub private reporting was enabled. The integration could not read the repository subscription (403), and the managed browser was unavailable. Account settings and external delivery are unverified.

## During a report

The designated incident owner controls access, decisions and reporter communications. A separate technical reviewer verifies the fix. If either role is unavailable, keep the affected operation paused. Use a random case identifier and retain the smallest necessary evidence. Record UTC time, exact commit and build digest, affected boundary, synthetic expected and actual result, known scope, severity rationale, containment owner and next review point. Exclude prompts, access keys, personal records, database copies and private identifiers from communications.

| Severity | Examples | Immediate decision |
|---|---|---|
| Critical | Unauthorized consequential action or widespread private data exposure | Stop affected dispatch and distribution, isolate hosts and preserve evidence |
| High | Cross-tenant event or policy access, approval bypass or duplicate effect | Disable affected path, revoke relevant access and check adjacent tenants |
| Medium | Bounded monitoring outage or incorrect confirmation without an effect | Mark evidence incomplete, isolate misleading output and investigate |
| Low | Documentation or diagnostic clarity with no security impact | Validate scope, track correction and regression check |

Treat uncertain impact at the highest credible severity pending evidence. Reassess on new information. Confirm whether an effect happened independently of telemetry. Escalate possible real-world data exposure to the responsible owner for applicable notification obligations.

## Contain, restore and close

- **Credential exposure.** Restrict local access and stop affected clients. Rotate the tenant role using the [operator procedure](../DEPLOY.md). Confirm the old token returns 401 and the new token has only the expected scope. If the store cannot be trusted, stop the service and recover offline first.
- **Uncertain write.** Fence all workers. Preserve the original operation key. Verify the application ledger independently for that tenant and exact action. Return None for incomplete evidence. Never replay a write to repair missing telemetry. Document who verified the outcome.
- **Storage loss.** Preserve the original database and sidecars. Reconcile effects after the snapshot. Restore to a new private directory and retest tenant separation, active revisions, access revocation and audit continuity before lifting the fence.
- **Fix.** Work privately on authorized local fixtures. Add regression coverage, have the independent reviewer repeat it, verify all supported Python versions and rebuild into a new directory. A release requires the owner's separate approval.
- **Disclosure.** Agree privately with the reporter on affected versions, mitigation, credit and timing. Obtain owner approval before posting an advisory. Close only after verification, communicate the decision privately, record residual risk and remove unneeded evidence under the approved retention policy.

Private acknowledgement template — “We received case [ID] for [version]. The current impact assessment is [scope or unknown]. We are checking [boundary]. Please keep further details in this channel. We will update you at [agreed review point].”
