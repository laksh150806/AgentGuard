# M5 release verification

The local Python 3.12.14 suites passed 141 core and 21 optional AgentDojo tests. The 19 new tests cover strict workflow lifecycle and recovery (12), generic proposal and protocol validation (3), and the optional clean pipeline (4). The browser, package, live model and framework exercises are additional checks outside this count.

- `python scripts/check.py`
- `PYTHONPATH=src:tests python -m unittest discover -s tests_optional -v` with the pinned upstream environment
- `python scripts/verify_history.py` reproduced 72 historical clean matrix rows, 29 archived native utility results, 8 local ledger and 8 deterministic cases, recounted 15 smoke cases and checked 8 file digests.
- `python scripts/verify_m5.py` reproduced all M5 comparisons from saved turns. No historical artifacts changed relative to 1414901.
- `python scripts/check_dist.py` built both distributions, installed them separately with no runtime dependencies in fresh virtual environments outside the checkout, imported the public API and checked version, typing marker, bundled monitor assets and the workflow, dispatch and verified execution examples.
- An additional environment installed the wheel and ran copied framework examples outside the repository with PYTHONPATH unset. Each of Python, generic tool calls, the Ollama protocol fixture, LangChain Core 1.9.6, LangGraph 1.3.6 and OpenAI Agents SDK 0.29.0 verified one authorized operation and rejected one mismatch. Pip dependency checks passed. A separate real local [Ollama generation](ollama-adapter.json) verified one archive operation. No external model was invoked.
- `python scripts/workflow_dashboard.py` checked rendered comparison values against the summary. The monitor browser exercise tested the private service and the recorded site at 360, 390 and 1280 pixels. The six policy cases and legacy evidence viewer passed at 360, 390 and 1024 pixels. The Render static release 03c3a01 passed both live exercises.

Locally verified distribution SHA-256 values are recorded below. Archive timestamps can differ on rebuild. There is no public package release.

| Artifact | SHA-256 |
| --- | --- |
| agentguard_research-0.5.0-py3-none-any.whl | `5948d6fc54fc79523d861bb3178a58bedcc9fb9f74e46e307b0aabd64c3ce512` |
| agentguard_research-0.5.0.tar.gz | `e4b34e18224161ccd20aa2327661f31a1b0910cef7c6d06875903984363ba116` |
