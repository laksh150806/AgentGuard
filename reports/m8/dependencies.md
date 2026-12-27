# Research isolation and dependency disposition

The [finding register](advisories.json) preserves every one of the 44 original matches, exact installed versions, IDs and aliases, GitHub Advisory Database severity, reported fixes, scope, remediation and residual exposure. There were 40 distinct primary advisory IDs. Four orjson identifiers occurred twice each. Unique severities were 1 critical, 7 high, 7 medium and 25 low at review. This is inventory matching, not a reachability exploit test.

| M7 package | M8 research resolution | Decision |
| --- | --- | --- |
| dnspython 2.9.0 | 2.9.2 | Upgrade |
| filelock 4.2.4 | 4.7.0 | Upgrade beyond both reported patch levels |
| opentelemetry-api 1.45.1 | 1.46.2 | Upgrade |
| pyasn1 0.6.4 | 0.6.5 | Upgrade |
| orjson 3.13.0 | Absent | No fix listed in the M7 scan. Updated upstream dependencies resolved with meteorjson. No import shim. |

The SDK core declares no required third-party packages. The historical environment is preserved for provenance only. It is excluded from the production package and no longer installed by default CI. The separate Python 3.12 research environment passed dependency checks, all optional tests, historical verification and M5 replay without orjson. The original pinned runs still describe their original environment. Never silently substitute a lock when regenerating those trials.

The new 70 public packages and 59 pinned optional example dependencies returned no known matches in separate pip-audit scans. The editable AgentDojo source is pinned by Git commit and outside those scans. SBOMs cover Python packages excluding installer tooling. Advisory coverage excludes the operating system, container base, local code, model binaries and future dependency resolutions. Version locks lack artifact hashes. Use a controlled wheelhouse with independently reviewed hashes before wider deployment.

## Recheck in isolation

Use separate virtual environments for research, frameworks, scanning and the core SDK. Check out ethz-spylab/agentdojo at 089ed468cf3ed0322acc66b0211f26d9d90dbf60. In the research environment run the following from AgentGuard.

```sh
python -m pip install -r reports/m8/research.txt
python -m pip install --no-deps -e ../agentdojo-upstream
python -m pip check
python scripts/sbom.py research
PYTHONPATH=src:tests python -m unittest discover -s tests_optional
python scripts/verify_history.py
python scripts/verify_m5.py
```

Use pip-audit 2.10.1 from the scanner environment to check each public package inventory. Review all skipped packages. Refresh on dependency changes and before distribution. Use GitHub advisory aliases for severity. Recheck installed extras separately in every host application.

```sh
pip-audit --disable-pip --no-deps -r reports/m8/research.txt -f json
pip-audit --disable-pip --no-deps -r reports/m7/frameworks.txt -f json
```

## Candidate distribution review

The core SBOM contains only agentguard-research. No project license file or license metadata grants distribution rights. Obtain an explicit owner decision before distribution. No license has been added. The framework SBOM includes the SDK and 59 additional packages. LangChain Core, LangGraph, OpenAI Agents and the separate research checkout of AgentDojo declare MIT licensing. Retain copyright and license notices when redistributing those components. Extras are resolved separately and are absent from the candidate archives. Inventory declarations are not a legal review. Resolve NOASSERTION entries, review all transitive notices, model terms and base image obligations before bundling any of them. No model, container or framework is part of the candidate wheel.

SHA256SUMS identifies the two privately built archives. From dist run `sha256sum -c ../reports/m8/SHA256SUMS` on the originals. Timestamps and toolchains can change rebuild hashes. These hashes do not authenticate a publisher.
