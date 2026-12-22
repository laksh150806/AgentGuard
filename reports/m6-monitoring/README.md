# Monitoring verification

The synthetic benchmark dispatched 300 read calls per configuration in one Python process. Each call used the same scalar validator, in-process handler, audit and receipt path. The memory exporter validates the event and discards it. The local HTTP exporter includes authentication, validation and SQLite commit. The timings are complete wall-clock dispatch measurements on the development machine. [Saved measurements](overhead.json) · [Benchmark](../../scripts/measure_monitor.py)

| Delivery | Median µs | p95 µs |
|---|---:|---:|
| Disabled | 8.67 | 14.47 |
| Memory | 18.45 | 71.08 |
| SQLite directly | 1,522.50 | 5,339.49 |
| Authenticated loopback HTTP | 2,397.39 | 4,068.28 |

The loopback median increased by 2,388.72 µs. SQLite grew from 36,864 to 540,672 bytes after 600 persisted calls, or 839.68 bytes per event including indexes and page allocation. The sample uses small successful reads. Alert-heavy traffic, different hardware, storage durability settings and backlog can change the costs.

The local browser exercise started a temporary service, sent synthetic events through the authenticated SDK exporter, restarted the server on the same file and checked the console at 360, 390 and 1280 pixels. It covered denied-call filtering, the receipt timeline, audit download, investigation queues, policy validation, activation and alert acknowledgment. The separate static build creates a temporary database, executes four synthetic sessions and publishes 11 calls and one explicit unsupported-claim signal.

The Python suites passed 126 core and 17 optional tests. Historical verification reproduced the scores of 72 native clean matrix cases, 29 archived native trajectories and 16 deterministic or recorded-model ledger cases without new inference. It also recounted 15 stored smoke outcomes and checked eight M1 file digests. Historical timing, resource use, failure conditions and model generation are observations from the original runs. [Offline verifier](../../scripts/verify_history.py)
