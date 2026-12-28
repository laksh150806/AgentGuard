# Proposed owner release procedure — no authorization granted

See the [0.7.0b2 channel decisions and evidence](B2.md). Use the original archives only for verification. Keep rebuilds in fresh directories.

The reviewed private rebuild is 0.7.0b2. The [changelog](../../CHANGELOG.md) covers upgrades and current restrictions. Use a fresh environment. Retain the old environment and a matched backup of both stores. Stop workers before migration and reconcile external effects before restoring service. [Deployment drill](../DEPLOY.md).

## Rehearse without publishing

Use a clean Linux checkout with Python 3.12 and the build frontend installed in an isolated tools environment. Choose a fresh output directory for each run. Never overwrite original archives. Source builds may resolve build dependencies. Record versions and use reviewed hashes before wider use.

```sh
export AGENTGUARD_DIST_DIR=$(mktemp -d)
python scripts/check_dist.py
python scripts/release_manifest.py
python scripts/onboarding.py
```

For original files verify `(cd dist/owner-review && sha256sum -c ../../reports/release/SHA256SUMS)`. For rebuilds create separate evidence. The current manifest script pins 0.7.0b2 and checks archive contents against the checkout. Adapt the version and approved license manifest for any new release. Never overwrite old evidence. Check all three supported Python minors, CLI entry points, optional framework environments and the [review steps](REVIEW.md). Verify the metadata, rendered README, notices, isolated install, SBOM and current advisories. If using Twine for metadata validation run only `python -m twine check "$AGENTGUARD_DIST_DIR"/*` in an isolated release environment.

## Gates for future authorized publication

1. Check redistribution scope, private intake, external findings, support ownership and release scope. Check registry name control and version availability. A GitHub repository name conveys no PyPI rights. Choose an unused version and rebuild once from a protected, reviewed commit. Require explicit approval of final hashes. A version update invalidates the current approval evidence.
2. For GitHub, verify maintainer MFA and branch restrictions. Prepare a signed tag and prerelease pointing to the approved commit only after owner permission. Review release notes, supported versions, known risks and checksum files. Attach only expressly cleared assets. A public prerelease is public distribution.
3. For PyPI obtain separate owner approval. Configure project ownership, recovery codes, MFA and a protected release environment with required human approval. Prefer PyPI Trusted Publishing bound to the exact repository, workflow and environment. Grant OIDC token permission only to the protected publish job. Pin actions and verify the two approved artifacts against hashes before submission. Never publish from a pull request, directory wildcard or unreviewed rebuild.
4. Verify package metadata and hashes from a clean installation after any approved distribution. If a problem is found halt rollout, preserve evidence, follow private triage, consider yanking the affected version and release a separately reviewed corrective version. Never reuse a published version.

No upload workflow, tag, registry reservation or public announcement is included.

### Rehearse without replacing previous evidence

Use new, empty paths per build. The SDK version is unchanged and filenames alone are insufficient to distinguish these private builds. From the repository root, with build installed, run the following in Bash.

```sh
run=$(mktemp -d)
export AGENTGUARD_DIST_DIR="$run/archives"
export AGENTGUARD_EVIDENCE_DIR="$run/verification"
mkdir "$AGENTGUARD_EVIDENCE_DIR"
python scripts/check_dist.py
python scripts/release_manifest.py --record
(cd "$AGENTGUARD_DIST_DIR" && sha256sum -c "$AGENTGUARD_EVIDENCE_DIR/SHA256SUMS")
python scripts/onboarding.py
```

Use no registry or upload steps. Do not reuse old private archives with a changed checkout. Archive comparison requires the exact corresponding source files.
