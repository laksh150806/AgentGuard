# M8 verification record

Linux CPU environment with a 2-core quota and 8 GiB memory cap. Checks used local synthetic data. All reviews and tests are first-party.

| Check | Observed |
| --- | --- |
| Core unittest discovery | 163/163 separately on CPython 3.11.18, 3.12.14 and 3.13.5 |
| Optional research tests | 21/21 on 3.12.14 with the new replay environment |
| Historical replay | 72 clean trials, 29 archived native utility results, eight local and eight deterministic ledger cases, 15 recounted smoke cases and eight manifest digests |
| M5 saved model turns | 24/24 assisted native utility and exact state, 12/12 assisted ledger correctness |
| Frozen deterministic matrix | Verified original traces, then executed 384 new runs and compared the aggregate file byte for byte |
| Framework invocation | Python, generic, Ollama protocol fixture, LangChain tool, compiled LangGraph node, Agents SDK local tool each verified the allowed case and denied the mismatched one |
| Inference | One fresh local archive example with the frozen Qwen digest verified in 16.081 s. Sixteen M7 probes scored offline |
| Installation | Separate wheel and sdist installs, archive integrity, import surface, typing marker, packaged console, workflow, dispatch, receipt and durable examples passed outside the checkout |
| Deployment | Native Linux and Compose started, /ready and /health returned 200, private event query without a token returned 401, rotation retained readiness. Checked monitor and journal restore, existing policy history and rejection of unsupported schema numbers |
| Chromium | Product interactions at 360, 390 and 1024 px. Local and recorded consoles at 360, 390 and 1280 px. Also checked initial layout at 320 and 768 px. No comprehensive accessibility audit |

The 184 tests count each unit test once. Browser checks, replay, package smoke tests and measurements are separate. Early setup failures included an incorrect Docker UID and unreadable copied source files. Running as the matching unprivileged owner with readable image code passed. An initial interpreter glob matched two paths. A dashboard assertion counted only the previous four latency bars and a browser selector also matched the skip link. The final checks target both series and the visible demo button.

## Reproduce

Use separate environments. See [research and scanner setup](dependencies.md) for the pinned upstream checkout. Chromium checks require Playwright with local Chromium or Chrome. Examples must use fictional data only.

```sh
python scripts/check.py
python scripts/verify_m8.py
python scripts/security_matrix.py heldout reports/m7/security --verify
python scripts/security_matrix.py heldout artifacts/new-matrix
cmp artifacts/new-matrix/summary.json reports/m7/security/summary.json
python scripts/model_security.py reports/m7/model
python scripts/review_repository.py
python scripts/security_dashboard.py
python scripts/workflow_dashboard.py
python scripts/build_mobile.py
python scripts/check_monitor.py
# Serve artifacts/mobile in another terminal on 127.0.0.1:3976
python scripts/check_monitor.py http://127.0.0.1:3976/monitor/
python scripts/check_policy_dashboard.py http://127.0.0.1:3976 "$(git rev-parse HEAD)"
git diff --exit-code 63daa6a HEAD -- reports ':!reports/m8'
```

With build installed in a separate development environment, run the following from the root.

```sh
python scripts/check_dist.py
python scripts/onboarding.py
# In a clean framework environment with pip and a fresh temporary directory
python -m pip install -r reports/m7/frameworks.txt
python -m pip install --no-deps dist/*0.7.0b1*.whl
python -m pip check
work=$(mktemp -d)
cp examples/{workflow,frameworks,uncertain}.py "$work"
(cd "$work" && unset PYTHONPATH && python frameworks.py python generic ollama langchain langgraph agents && python -I uncertain.py)
```

Use [private deployment instructions](../../docs/DEPLOY.md) for the container and recovery drill. Only with the existing cached model and pinned loopback Ollama runtime, use `PYTHONPATH=src python examples/ollama_workflow.py artifacts/new-archive.json` for a new inference trial. Never overwrite an original. Repeat measurements using unused paths on the same machine. Browser checks assess visible behavior. Container health does not imply production suitability.
