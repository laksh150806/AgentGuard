# AgentGuard 0.7.0b2 · independent reviewer brief

**For owner review. No appointment, external assessment or certification.** The proposed review covers [985a97760c726c6876412cf5df9523b30448ec3c](https://github.com/laksh150806/AgentGuard/tree/985a97760c726c6876412cf5df9523b30448ec3c). Use current [incident procedures](INCIDENT.md) for coordination. Older operational wording in the frozen source archive predates these approvals.

## System and evidence

AgentGuard is a model-independent Python SDK. Original contributions use [Apache-2.0](../../LICENSE). [NOTICE](../../NOTICE) describes third-party boundaries. The developer supplies trusted facts and registers tools. A model can suggest arguments but cannot grant permission. The dispatcher checks the proposal against host intent, evidence, policy and approvals before a registered handler can execute. A host verifier compares state and the runtime issues a receipt. The optional local monitor receives structured events. Tenant and role scope come from server credentials.

First-party checks passed **201 tests** (180 core, 21 optional research). The [package report](../../reports/rights-b2/README.md) identifies checksums and installed environments. Test counts are a starting point for independent replication. They do not measure coverage of arbitrary tools.

## Questions for the reviewer

| Boundary | Independent observation requested |
|---|---|
| Authorization | Compare allowed and denied requests with handler entry counts and before/after state. Check missing evidence, incorrect scope and revoked approval. |
| Tenant isolation | Use two fictional tenants, overlapping identifiers and scoped roles. Check queries, alert acknowledgments and policy history for unintended reads or changes. |
| Completion | Compare receipts and displayed claims against actual effects for verified, denied, partial and uncertain writes. Retain model text separately. |
| Recovery | Check duplicate delivery, interruption and restart with the same key. Verify no blind retry and require application evidence for reconciliation. |

[Threat model](../THREAT_MODEL.md) · [Architecture and reproducibility](REVIEW.md) · [Assessment worksheet](CHECKLIST.md)

Only isolated synthetic fixtures on a trusted Linux host are in scope. No live endpoints, network testing, customer data, paid inference or external accounts. The host, state verifier, filesystem and handlers are trusted. Calls outside the dispatcher, compromised hosts, arbitrary prose, distributed writers and exactly-once external effects are outside the guarantees. Lost journal records can invalidate deduplication. Stop on unexpected sensitive data or scope uncertainty.

## Reproduce from the approved handoff

Confirm the full SHA independently. From the kit directory use a fresh disposable environment with Python 3.12. Inspect the archive before extraction.

```sh
set -eu
sha256sum -c SHA256SUMS
test "$(cat REVISION)" = 985a97760c726c6876412cf5df9523b30448ec3c
dest=$(mktemp -d)
tar -xzf source.tar.gz -C "$dest"
cd "$dest/AgentGuard"
python scripts/check.py
python scripts/security_matrix.py heldout reports/m7/security --verify
```

For the optional 21 tests use the [isolated replacement research profile](../../reports/m8/dependencies.md) and pinned upstream checkout in [CI](../../.github/workflows/core.yml), then run `PYTHONPATH=src:tests python -m unittest discover -s tests_optional -v`. Keep optional dependencies separate from the SDK. Use a verified Git checkout of the same SHA for commands requiring Git metadata. Record skipped checks and any differing results.

Return a private report covering revision, environment, tested assumptions, evidence, impact, exclusions, suggested fixes and independent retest. Use [private reporting](../../SECURITY.md) for findings. Agree on confidentiality and disposal before access. Any further contact or material transfer requires separate owner approval.

## Referral channels

The owner reported outreach to OWASP Chennai on December 30, 2026. These public listings are referral options only. Availability, affiliation of respondents, delivery and willingness to work without fees remain unconfirmed. See the [handoff checklist](B2.md#independent-review-handoff) before taking any further action. Never post findings to lists or general forms.

1. [OWASP Chennai](https://owasp.org/chapters/chennai) — the [chapter directory](https://github.com/OWASP/www-chapter-chennai/blob/master/info.md) lists owasp-chennai@owasp.org. Treat this as a mailing list. For a direct inquiry choose a [listed chapter lead](https://github.com/OWASP/www-chapter-chennai/blob/master/leaders.md) instead.
2. [Chennaipy list owners](https://mail.python.org/mailman3/lists/chennaipy.python.org/) — chennaipy-owner@python.org for an organizer referral to a Python maintainer familiar with SQLite and concurrency.
3. [IIIT Hyderabad, Centre for Security, Theory & Algorithmic Research](https://cstar.iiit.ac.in/) — cstar.cstar@iiit.ac.in for referral to a faculty-supervised systems security reviewer.
4. [Amrita Vishwa Vidyapeetham, RAISE Labs](https://www.amrita.edu/center/amrita-center-for-cybersecurity-systems-and-networks/raise-labs/contact/) — official contact form for a cybersecurity research referral. Seek a supervisor with application security and recovery expertise.
