# Controlled evaluation operating agreement

**Decision pending.** Copy the records below into a private owner log. Each requires an affirmative dated decision. Keep addresses, access details and case links out of Git. Approval of a role grants no publication rights.

## Responder decisions

- **Primary.** “I, Laksh Nagori, accept primary incident response from [date]. I will check private advisories at 10:00 IST on working days, claim or delegate each case, contain risk and pause affected evaluation during coverage gaps. My private escalation route is [route]. My next coverage review is [date].” Record approve, revise or decline and the actual availability window.
- **Backup.** Unassigned. Obtain the maintainer's own recorded acceptance of the 14:00 IST check, absence coverage, confidential handling, escalation and confirmed handoffs. Record scope, start and end dates, conflicts and owner countersignature. Verify MFA and minimum necessary access before relying on coverage. Never share a login. If advisory access requires excessive privileges, keep the role open.
- **Handoff.** Use [incident procedures](INCIDENT.md). Send only the case alias, severity, containment state and next decision through the agreed private route. The recipient confirms ownership and access. Record both timestamps. If unanswered, retain responsibility and pause affected evaluation. On withdrawal transfer open cases, revoke access and confirm disposal of working copies. Review coverage monthly and after any role change.
- **Notification proof.** For each accepted responder record settings rechecked, queue visibility, genuine event time, GitHub receipt, email receipt if selected, acknowledgement and accepted transfer. Mark missing observations unknown. A local alert drill and an enabled reporting form cannot establish delivery.

## Support boundary

Best effort for 0.7.0b2 on a trusted Linux host, Python 3.11–3.13 and synthetic inputs. No on-call service, guaranteed response or fix time, bounty, remote troubleshooting or production recovery. Older snapshots, third-party model quality and custom infrastructure are outside support.

| Request | Handling |
|---|---|
| Installation, documented examples or usability | Use the [public support form](https://github.com/laksh150806/AgentGuard/issues/new?template=support.md) with sanitized steps. During an approved evaluation review weekly, reproduce locally and record documentation fix, confirmed defect, duplicate or out of scope. |
| Possible unauthorized effect, privacy exposure, approval failure or misleading receipt | Stop the affected workflow. Use [private reporting](../../SECURITY.md). Claim the case, classify impact, agree on the next update and escalate critical or high impact immediately upon discovery. Never ask for live credentials. |
| Lost state or ambiguous completion | Fence workers and preserve the original key. Require application reconciliation. Leave the action uncertain if evidence is incomplete. |
| Withdrawal or deletion | Use the agreed private route and [disposal procedure](../../PRIVACY.md). No explanation required. |

At each agreed update report known impact, containment, unresolved evidence and next checkpoint. Reopen on recurrence. Close sensitive cases only after a separate reviewer verifies the fix or the owner records the reason for an alternative disposition. Critical or high unresolved risk blocks enrollment. Disclosure and release require separate approval.

## Future beta procedure

1. Before inviting anyone, close the [release gates](MATRIX.md) applicable to evaluation. Record owner acceptance of support scope, coverage calendar, private route, [privacy rules](../../PRIVACY.md), data custodian and deletion review dates. Complete external review and retests. Record a separate cohort decision with capacity, dates and stop criteria.
2. Offer participation privately only after approval. Obtain voluntary acceptance of synthetic-only use, local deployment, feedback visibility and exit terms. Assign an alias. No identity documents, shared tokens, production access or mandatory feedback.
3. Confirm the approved revision and checksums. Run the [walkthrough](ONBOARDING.md) on a disposable host. Record whether the participant can distinguish verified, denied and uncertain effects. Stop on unexplained effects or exposure.
4. Offer the [optional public feedback form](https://github.com/laksh150806/AgentGuard/issues/new?template=beta.yml). For private usability feedback use the agreed channel. Triage weekly, deduplicate, reproduce with fictional data and return a disposition. Track anonymous counts of setup failures, confusing outcomes and resolved problems. Keep security findings private.
5. At exit confirm revocation, reconciliation, deletion and any backup expiry. At cohort end review remaining incidents and support load. No automatic extension or next cohort.
