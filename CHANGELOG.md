# Change log

## 0.7.0b1 · private evaluation candidate

PEP 440 prerelease corresponding to SemVer 0.7.0-beta.1. No public distribution authorized.

- Added typed storage and event interfaces, local administration commands, credential file reload and readiness checks.
- Serialized same-instance journal writer admission. SQLite commits still use FULL synchronization. Review latency regressions at lower concurrency.
- Updated the packaged console with recorded M8 comparisons. Isolated the original research lock from the new replay environment.
- Existing dispatcher, workflow and environment credential entry points remain available. For upgrades from 0.6.0 stop writers, back up both databases and use [the offline procedure](docs/DEPLOY.md). Use a new virtual environment. Restore previous code and a consistent pre-upgrade database together if reverting. Reconcile any later effects first.

## 0.6.0 · M7

Single-host journal, application reconciliation, synthetic domain evaluation and independent state checks.
