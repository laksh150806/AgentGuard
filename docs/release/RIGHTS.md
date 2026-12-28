# Owner decision on distribution

The owner authorized [Apache-2.0](../../LICENSE) for original AgentGuard contributions. Copyright 2026 Laksh Nagori. See [NOTICE](../../NOTICE) for research attribution. Upstream materials and historical research artifacts remain outside this grant. Preserve license and notice files in redistributions and mark modified files as required by section 4. Release approval governs official project channels.

## Historical comparison and pre-grant review

| Option | Distribution and integration | Commercial implications |
|---|---|---|
| [MIT](https://opensource.org/license/mit) | Include copyright and permission notice with copies or substantial portions. No express patent grant. | Low integration friction. Closed forks allowed. Monetize support and managed services, with little leverage against competing distribution. |
| [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) | Include license, retain required attribution, mark changed files and carry applicable NOTICE text. Express patent terms and patent termination conditions. No general trademark grant. | Permissive proprietary embedding. Compete on operations, integrations, support and assurance. Others can offer competing services. |
| [AGPL 3.0](https://www.gnu.org/licenses/agpl-3.0.html) | Strong copyleft. Conveying covered combined works carries source and licensing obligations. Modified programs must offer corresponding source to remote network users under section 13. Boundaries need legal review. | Commercial use allowed. Some organizations avoid copyleft SDKs. Separate commercial terms require sufficient rights from all contributors. |

## Provenance before any transfer

At 5aae9b7 there is no root license or project license metadata and GitHub reports no license. Public visibility does not establish general redistribution rights. Git history shows multiple author names including case variants. Use `git shortlog -sn 5aae9b7` and file history to reconcile contributors, assignments, employer or school claims, generated contributions and third-party snippets. Account names cannot prove title. Record consents privately. Decide SDK, documentation, evaluation data, branding and website scope separately. For limited reviewer access obtain authority and written evaluation terms even if general licensing is deferred.

## Candidate boundaries

- Review only the two archives named by [the candidate inventory](../../reports/release/manifest.json). Include repository-authored Python, typing marker, local console assets, build metadata and only reviewed first-party source extras. Research bridges are Python adapters. External frameworks, evaluation packs and model files are separate. No authorization to redistribute is implied.
- Exclude reports, upstream tasks and fixtures, historical locks, model weights, templates, Ollama binaries, Docker base layers, downloaded wheels, credentials, private databases, user traces and review bundles. Recheck packaged console aggregates and test snippets for content rights. Retain the existing [AgentDojo MIT notice](../../reports/2026-10-25/AGENTDOJO-LICENSE) with any permitted separate copies or substantial extracts.
- The cached Qwen3 4B Instruct model includes an Apache 2.0 license layer. Verify the exact upstream model, quantization provenance, notices and changes before any separate redistribution. Do not infer runtime or dataset licenses from the model. The SDK needs no model.
- [SBOMs and scan limits](../../reports/m8/dependencies.md) cover the tested optional stacks. LangChain Core, LangGraph and OpenAI Agents declare MIT terms. Recheck actual resolved versions and missing declarations. Review applicable license texts, notices, source obligations and container layers before bundling anything else.
- After written approval, add only authorized license files, correct metadata and attribution, rebuild under a new immutable version and repeat all checks. Owner must approve exact hashes independently of the licensing decision. Obtain qualified advice if scope or compatibility is unclear.
