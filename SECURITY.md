# Reporting a security concern

**[Report a vulnerability privately on GitHub](https://github.com/laksh150806/AgentGuard/security/advisories/new).** Sign in and use the private form, also available through the [Security tab](https://github.com/laksh150806/AgentGuard/security). GitHub private vulnerability reporting is enabled. Laksh Nagori is the approved primary responder. Backup coverage and notification delivery remain unverified.

Do not post vulnerability details in public issues or discussions. If the private form is unavailable, open a public issue titled “Private security contact requested” with only the contact request. Wait for a confirmed private channel before sharing details.

Privately provide the affected revision, observed impact, synthetic reproduction, expected behavior and any suggested remediation. Remove credentials, personal records and private logs. Never test a deployed service without authorization. Coordinate disclosure with the maintainer. No bounty or response-time commitment is offered.

## Scope

The SDK checks requests crossing its dispatcher. The host controls identity, grants, trusted facts, policy versions, evidence, approval expiry, snapshots and handler behavior. Protect the process and database directory. A local user able to modify code, records or policies is outside this boundary. Use synthetic data in this research project.

See the [threat model](docs/THREAT_MODEL.md), [M7 software review](reports/m7/review.md) and [SDK limits](docs/SDK.md). Use the dependency-free core separately from historical research environments. There is no certification or independent external audit.

## Candidate boundaries

Establish a monitored private contact before external enrollment. See [data handling and deployment responsibilities](docs/BETA.md) and [the current advisory inventory](reports/m8/dependencies.md). Rotate any exposed credentials from the affected host, restrict access to private backups and preserve minimal incident evidence. Never attach a production database to an issue.

## Controlled evaluation procedure

Maintainers should follow the [incident response runbook](docs/release/INCIDENT.md) for the active primary assignment, notification checks, triage, containment and closure. The primary checks the private queue at 10:00 IST on working days. This internal checkpoint carries no response deadline. Use the private advisory thread for coordination. Keep technical evidence out of public feedback forms.

### Handling a report

1. The designated owner or delegate acknowledges privately, limits access, records affected versions and removes unnecessary identifying material. Use synthetic records for reproduction. Pause affected evaluation if impact is unclear.
2. Classify by observed impact and prerequisites. Critical includes unauthorized consequential execution or broad tenant exposure. High includes approval bypass or cross-tenant access. Medium includes bounded availability loss or misleading receipts without a privileged effect. Low includes limited documentation defects. Escalate uncertainty and record the rationale.
3. The owner coordinates containment, key rotation where relevant and preservation of minimal evidence. Prepare fixes privately using the advisory workspace when available. Add a regression for the violated invariant. Require a separate reviewer for sensitive changes. Recheck permissions, recovery, packaging and dependency status.
4. Agree on disclosure timing and optional credit with the reporter. Document affected versions, mitigation, fixed build and hashes. Obtain owner release approval before any advisory publication or upload. Coordinate downstream notice through approved channels. Retain only necessary records and close after retest.

Only the current private 0.7.0b2 evaluation candidate is in scope for best-effort maintenance. Older research snapshots have no patch commitment. No stable support branch, SLA or bounty exists. For ordinary setup questions use the sanitized support template. Authorization and privacy reports stay private.
