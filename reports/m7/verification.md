# M7 verification record

Run from a checkout on Linux. Keep the optional AgentDojo dependencies isolated. The [review](review.md) lists known advisory matches.

| Exercise | Observed |
| --- | --- |
| Core unittest discovery | 157 passed |
| Optional AgentDojo tests | 21 passed |
| Historical verification | 72 prior clean rows, 29 archived native utility rows, 8 local and 8 deterministic ledger cases, 15 smoke results recounted and 8 checksums |
| M5 native and ledger replay | All conditions matched saved scores and traces |
| Independent deterministic rescoring | 384 rows verified, release rerun matched aggregate JSON |
| Local Qwen probe | 16 fresh responses saved and replayed |
| Private monitoring browser | 360, 390 and 1280 px with restart, role controls, policy activation, alert acknowledgment and export |
| Recorded Render monitor | 360, 390 and 1280 px with direct evaluation, workflow and SDK links |
| Original Render viewer | 360, 390 and 1024 px, six policy cases and historical traces |

The 178 unittest cases include 12 new durable execution tests, three independent verification tests and one request boundary test. Browser, package, framework examples, load measurements and local inference are separate exercises. The public dashboard build ea9238f passed both deployed browser checks.

## Distribution verification

Run `python scripts/check_dist.py` with the development package build installed. This builds both artifacts and installs each alone with no runtime dependencies in temporary virtual environments outside the repository. Public imports, version, typing marker, bundled console resources, archive content, wheel RECORD hashes, Python source equality and four examples passed. Timestamps can change future hashes.

| Local SDK artifact | SHA-256 |
| --- | --- |
| agentguard_research-0.6.0-py3-none-any.whl | `258221e459640a0607118f2dae31edb2801abbc5cab7428c8f1574962bc235bf` |
| agentguard_research-0.6.0.tar.gz | `83ca7de976f66c05c16baaaf7f28e7febcae5d4d81bec15de4d82c931470f4db` |

In a separate framework environment, install [the tested versions](frameworks.txt) and the wheel. Copy examples/workflow.py, durable.py and frameworks.py to a temporary directory, unset PYTHONPATH and run the following there.

```sh
python frameworks.py python generic ollama langchain langgraph agents
python durable.py
python -m pip check
```

The installed package reproduced the [source example output](frameworks.log) and the restart example returned the original reference with no second write. Pip reported no broken requirements. No package was published.

Use Playwright and Chromium for the local and public dashboard checks.

```sh
python scripts/check_monitor.py
python scripts/check_monitor.py https://agentguard-laksh.onrender.com/monitor/
python scripts/check_policy_dashboard.py https://agentguard-laksh.onrender.com "$(git rev-parse HEAD)"
```
