# 0.7.0b2 licensing and package verification

Owner-authorized Apache-2.0 for original contributions. See [scope and attribution](../../NOTICE). No independent legal certification, external assessment or publication approval. Private artifacts remain in dist/rights-b2. Earlier builds are unchanged.

[SHA-256](SHA256SUMS) · [Exact archive inventories](manifest.json) · [Installed core inventory](sbom-12-whl.json)

First-party Linux checks passed. 180 core and 21 optional tests ran on Python 3.12.14. The build used setuptools 84.2.1. Both packages passed archive inspection, public imports, dependency checks, SPDX metadata and installed LICENSE and NOTICE byte comparisons in six fresh environments. Each Python minor has separate wheel and source installation inventories here. The 3.11 environment seed included packaging 26.4. The SDK declares no mandatory runtime dependencies. These inventories exclude optional stacks and are not fresh vulnerability scans.

    3.11.18 agentguard_research-0.7.0b2-py3-none-any.whl PASS
    3.11.18 agentguard_research-0.7.0b2.tar.gz PASS
    3.12.14 agentguard_research-0.7.0b2-py3-none-any.whl PASS
    3.12.14 agentguard_research-0.7.0b2.tar.gz PASS
    3.13.5 agentguard_research-0.7.0b2-py3-none-any.whl PASS
    3.13.5 agentguard_research-0.7.0b2.tar.gz PASS

## Reproduction

Follow the [fresh output procedure](../../docs/release/PUBLICATION.md) with build installed. For the original files use the commands below from the repository root. For a rebuild substitute its distribution directory and record new hashes. Build timestamps can affect the bytes.

```sh
export AGENTGUARD_DIST_DIR="$PWD/dist/rights-b2"
(cd "$AGENTGUARD_DIST_DIR" && sha256sum -c ../../reports/rights-b2/SHA256SUMS)
python scripts/release_manifest.py
python scripts/check.py
# Use the isolated research interpreter for the optional tests
PYTHONPATH=src:tests python -m unittest discover -s tests_optional -v
# With uv and the three interpreters available locally
set -e
for py in python3.11 python3.12 python3.13; do
  for file in "$AGENTGUARD_DIST_DIR"/*; do
    work=$(mktemp -d)
    uv venv --seed --python "$py" "$work/env"
    exe="$work/env/bin/python"
    "$exe" -m pip install --no-deps "$file"
    "$exe" -m pip check
    "$exe" -I scripts/verify_licensed_install.py
    "$exe" scripts/sbom.py core > "$work/inventory.json"
  done
done
```
