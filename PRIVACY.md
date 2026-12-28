# AgentGuard privacy and telemetry

This notice covers the recorded website, local SDK and proposed synthetic evaluation of 0.7.0b2. External enrollment is closed. The operating rules below require owner adoption before anyone joins. They do not imply automatic deletion by software.

## Where information goes

- **Website.** The public demo reads recorded synthetic results and runs its controls in the browser. It has no beta signup form, application analytics beacon or live connection to a participant's monitor. Loading it sends ordinary web requests including network address and browser headers to [Render](https://render.com/privacy). Following links or using issues and advisories involves [GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). Their retention and account controls apply independently.
- **Local application.** The SDK does not send usage data to the project. The application controls handlers, model calls, logs, evidence, receipts, policy snapshots and execution storage. Treat these as sensitive. Use fictional inputs and opaque aliases. Keep service credentials separate from data, restrict local permissions and encrypt disks and backups.
- **Optional monitor.** Enabling an exporter sends data to the configured destination. The built-in event schema carries session, request, call, decision and receipt IDs, a tool alias, event kind, write and validation flags, intent, authorization, reason, execution and verification codes, optional workflow status, CPU and elapsed times. The service associates events with a tenant and time to support investigation and alerting. IDs and timing can link activities. Never put personal details in aliases. The event schema excludes raw prompts, arguments, results and tokens. Authentication credentials travel separately to the service. Keep HTTP on loopback. Review custom exporters independently.
- **Voluntary feedback.** Public GitHub issues expose the author's handle and submission. Provide only versions, a fictional example and expected versus observed behavior. Do not submit private logs, databases, screenshots, contact details, credentials or customer data. Report security concerns [privately](SECURITY.md). No marketing list or secondary use of private evaluation records.

## Retention and responsibilities

| Record | Control and disposal |
|---|---|
| Monitor events and alerts | Local operator sets --days, default 30 days, range 1–3650. A running server schedules cleanup roughly every minute. Downtime and storage errors delay it. Check expiry after restart. Pruning does not securely erase SQLite pages. |
| Policies, change history, durable keys and receipts | No event TTL applies. Use separate disposable evaluation stores. At exit stop workers and revoke access. Resolve every pending effect against application evidence and rule out redelivery before retiring keys. Isolate unresolved records, review weekly and never retry to facilitate deletion. |
| Local exports, databases, sidecars, logs and backups | Operator removes disposable copies at exit after safe reconciliation. Expire backup copies within 30 days of retirement. Keep any exception restricted with a reason, owner and weekly review. Reapply deletions before a restore goes online. |
| Private beta coordination and reviewer working files | Owner and approved reviewer keep only an alias, scope, decisions and necessary sanitized notes. Remove working copies within 30 days of exit or review closure. Reviewers confirm deletion. Retain only anonymous summaries. |
| Private incident evidence | Restrict to assigned responders and approved fix reviewers. Remove unnecessary data immediately and local evidence within 30 days of closure. Document any required preservation, review monthly and delete when released. GitHub controls hosted records. |
| Public issues, commits and reports | Public history and third-party copies may persist indefinitely. Avoid personal data. Project operators cannot promise removal from forks, archives or provider records. |

## Correction, withdrawal and deletion

For local data contact your operator. For a future cohort use its agreed private owner channel and a case alias. For public content edit your own submission or request moderation through GitHub. If sensitive information leaked, revoke exposed credentials and use the private security route. Do not post identifiers publicly to prove identity.

The responsible operator verifies the requester through the original channel, inventories active stores, exports and backups, and checks outstanding operations before retiring a disposable store. Never remove a shared database to satisfy one request. There is no automatic per-person purge. Restrict access during review, verify removal in active copies, record residual backup expiry or a justified hold and confirm the result privately. Keep only a sanitized decision and review date until closure. Apply the same process to restored copies.
