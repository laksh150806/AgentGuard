# Change log


## 0.7.0b2 · private packaging candidate

Original contributions now carry Apache-2.0 metadata, LICENSE and NOTICE. Third-party terms remain separate. No runtime or storage migration from b1. Install in a fresh environment to avoid mixing candidates. Publication and enrollment remain on hold.

## 0.7.0b1 · private evaluation candidate

PEP 440 prerelease corresponding to SemVer 0.7.0-beta.1. No public distribution authorized.

- Added typed storage and event interfaces, local administration commands, credential file reload and readiness checks.
- Serialized same-instance journal writer admission. SQLite commits still use FULL synchronization. Review latency regressions at lower concurrency.
- Updated the packaged console with recorded M8 comparisons. Isolated the original research lock from the new replay environment.
- Existing dispatcher, workflow and environment credential entry points remain available. For upgrades from 0.6.0 stop writers, back up both databases and use [the offline procedure](docs/DEPLOY.md). Use a new virtual environment. Restore previous code and a consistent pre-upgrade database together if reverting. Reconcile any later effects first.

## 0.6.0 · M7

Single-host journal, application reconciliation, synthetic domain evaluation and independent state checks.

### Owner-review rebuild of 0.7.0b1

The SDK runtime is unchanged from the M8 checkpoint. The source archive includes a disposable monitoring walkthrough, recovery regression tests and updated operator documentation. Use the new manifest to identify this private rebuild. Preserve previous archives separately. For evaluation install in a new environment and follow the existing offline upgrade procedure. Keep the service on loopback, restrict to synthetic data and reconcile unresolved writes before resuming. No public release is authorized.

### Private storage hardening rehearsal

Deployed monitors require an existing owner-only store. Replacements stop active journal and monitor operations until the host verifies the restore and restarts. Credential rotation requires the existing database. Review [upgrade and recovery](docs/DEPLOY.md) before migrating from earlier builds. Keep old archives separate and identify private builds by hash. No new package has been published.
