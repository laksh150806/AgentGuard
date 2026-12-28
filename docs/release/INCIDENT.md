# Private incident and disclosure runbook

Scope is the owner-operated synthetic evaluation. Intake is **not operational** until the owner verifies a private channel, assigns a primary responder and a backup, and confirms notifications. No service deadline or staffed on-call function is implied. Follow [SECURITY.md](../../SECURITY.md) for reporting. Keep incident records out of this public repository.

## Establish intake

1. A repository administrator opens [security settings](https://github.com/laksh150806/AgentGuard/settings/security_analysis), selects Advanced Security or Code security and enables Private vulnerability reporting. This free public-repository feature does not require buying a security plan. Do not enable paid products.
2. Check `gh api repos/laksh150806/AgentGuard/private-vulnerability-reporting --jq .enabled` returns true. If the GitHub integration can read settings but cannot change them, use the owner's settings page. Do not send credentials to anyone.
3. Check the reporting button from a non-maintainer view. In a separately authorized exercise, submit only an agreed harmless identifier privately and confirm the intended maintainers receive it, can reply, and can close it. Never use a public issue to test confidentiality. Record the result privately. Enabling alone does not verify delivery.
4. If unavailable, pause external intake until the owner approves an alternative restricted channel with access, revocation and deletion controls. A public contact request must contain no details.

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
