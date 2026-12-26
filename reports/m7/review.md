# M7 software and supply-chain review

This is a first-party defensive review. No hosted system was security tested. The independent evaluator uses a separate state oracle written in this project. No third party certified it.

## Findings and decisions

- **Research dependencies need remediation.** Pip-audit 2.10.1 reported 44 advisory matches in the frozen 71-package AgentDojo environment. See [machine-readable IDs, aliases and reported fixes](dependencies.json). These are advisory matches, not a count of reachable vulnerabilities. The SDK imports none of these packages for core enforcement. Isolate historical replay from secrets, sensitive input and production. Do not use this lock to deploy an application. A replacement research environment needs a separate compatibility study before adoption.
- The 59 pinned public packages in the separate [framework environment](frameworks.txt) returned no known matches. The local editable AgentDojo project, SDK source, OS packages and Ollama binaries are outside this advisory check. The SDK has zero required runtime packages. Optional extras specify compatibility ranges. Lock and verify artifacts independently when deploying. The historical dependency file pins versions without package hashes.
- The local [secret-pattern check](secret-review.json) inspected 605 unique reachable blobs through 416636e, plus tracked filenames. It found no matching private key, selected provider token, credentialed database URI or suspicious filename. Pattern checks can miss secrets. This does not cover untracked files, external logs or unrelated refs.
- Monitoring binds to IPv4 loopback. Explicit tenant and role assignments control ingest, viewing and management. The service now rejects ambiguous sensitive headers, duplicate query parameters and unexpected host names. The local API uses bearer tokens, synchronous export, rate limiting and plaintext local storage. Use a private directory and separate random credentials. The API is unsuitable for public network exposure. Telemetry omits prompts, principal, arguments and payloads. Host-selected aliases, policies and database backups still need review.
- The default event retention is 30 days. Alert and event expiry does not securely erase freed pages. Policy history and durable execution records persist until the application retires them. Journal binding digests can reveal low-entropy inputs by comparison. Never prune an operation key while retries remain possible.
- CI uses read-only repository permissions and disables persisted credentials. Historical replay runs trusted synthetic research code. Avoid secrets on that runner. Wheel verification checks installed public imports, package metadata, console resources, dependencies and archive member integrity. A checksum is not a publisher signature.

| Historical package | Matches | Fix versions reported by the tool |
| --- | ---: | --- |
| dnspython 2.9.0 | 1 | 2.9.2 |
| filelock 4.2.4 | 30 | 4.2.12 or 4.3.0 depending on advisory |
| opentelemetry-api 1.45.1 | 1 | 1.45.2 |
| orjson 3.13.0 | 8 | None listed |
| pyasn1 0.6.4 | 4 | 0.6.5 |

## Recheck

Run in an isolated review environment with pip-audit installed. Only public dependency names and versions are needed. Package advisory metadata can change. A nonzero result is expected for known findings.

```sh
python scripts/review_repository.py
pip-audit --disable-pip --no-deps -r reports/2026-10-25/requirements-agentdojo.txt
pip-audit --disable-pip --no-deps -r reports/m7/frameworks.txt
```
