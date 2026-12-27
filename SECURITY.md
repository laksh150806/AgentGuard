# Reporting a security concern

Use the [repository security page](https://github.com/laksh150806/AgentGuard/security) if private reporting is available. At the M7 review GitHub private vulnerability reporting was disabled. If no private channel appears, ask the maintainer for one through a public issue titled “Private security contact requested”. Include only the contact request. Wait for a confirmed private channel before sharing technical details.

Privately provide the affected revision, observed impact, synthetic reproduction, expected behavior and any suggested remediation. Remove credentials, personal records and private logs. Never test a deployed service without authorization. Coordinate disclosure with the maintainer. No bounty or response-time commitment is offered.

## Scope

The SDK checks requests crossing its dispatcher. The host controls identity, grants, trusted facts, policy versions, evidence, approval expiry, snapshots and handler behavior. Protect the process and database directory. A local user able to modify code, records or policies is outside this boundary. Use synthetic data in this research project.

See the [threat model](docs/THREAT_MODEL.md), [M7 software review](reports/m7/review.md) and [SDK limits](docs/SDK.md). Use the dependency-free core separately from historical research environments. There is no certification or independent external audit.

## Candidate boundaries

M8 review confirmed that GitHub private vulnerability reporting remains disabled. Establish a monitored private contact before external enrollment. See [data handling and deployment responsibilities](docs/BETA.md) and [the current advisory inventory](reports/m8/dependencies.md). Rotate any exposed credentials from the affected host, restrict access to private backups and preserve minimal incident evidence. Never attach a production database to an issue.
