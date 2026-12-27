# Contributing

Start with the [quickstart](docs/QUICKSTART.md). Discuss the smallest useful change through a [public issue](https://github.com/laksh150806/AgentGuard/issues/new/choose) using only fictional examples. For security concerns follow [SECURITY.md](SECURITY.md) privately.

Work on a branch. Preserve frozen plans, results and raw failures. Keep framework imports optional and checks inside the shared dispatcher. Add regression coverage for success, refusal, errors and recovery. Run the following before proposing a patch.

```sh
python scripts/check.py
python scripts/build_mobile.py
python scripts/security_dashboard.py
python scripts/security_matrix.py heldout reports/m7/security --verify
```

Report environment, checks and limitations. Use the [replay environment](reports/m8/dependencies.md) for benchmark changes. Never include credentials, generated databases or private records. Confirm rights to contribute with the owner before submitting code given the unresolved project license. Follow the [conduct rules](CODE_OF_CONDUCT.md).
