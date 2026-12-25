# How much does each project type need?

> **Category** · Foundations | **Stack** · GitHub projects | **Lifetime** · Every audit | **Checked** · 2026-12-09

## Profile

Four project types set the bar. The audit decides the type first, then rates every item. A rating is a recommendation to the maintainer, not a gate: **E** essential (missing it hurts users or the project now), **R** recommended (worth doing when time allows), **O** overkill (skip and say so), **-** not applicable.

| Type | How to recognise it | What changes |
|---|---|---|
| **Solo app** | One person owns most commits (top-ten share above about 75%); ships a signed app or a binary installer; a macOS menu bar app with a helper is the typical case | Security, signing and updates matter most; governance and contributor machinery matter least |
| **Library** | Published to a registry; other projects depend on it | Changelog, versioning, CI on every pull request and a security policy are essential because downstream users upgrade on your word |
| **CLI** | Installed from a package manager or a release tarball, run from a terminal | Checksums, a package-manager path and tests on every PR; no update channel needed |
| **Large project** | Several maintainers with different areas, a company or foundation behind it, hundreds of open items | Ownership, governance, review rules, supply-chain hardening and triage automation start to pay |

Size is people, not stars: Stats has 44,000 stars and one maintainer (93% of the top-ten commits), so it is a solo app. Use the contributor absence factor from the audit script (1 or 2 means solo or near-solo) and look for `CODEOWNERS`, `OWNERS` or a governance file to confirm a large project.

## Rules

1. **Never push bureaucracy on a solo project.** For a solo app the report lists 15 essential items out of 53; the large-project column lists 28. Overkill items for a solo app (CODEOWNERS, governance file, PR template, code of conduct, stale bot, SBOM, reproducible builds, Scorecard badge, Best Practices badge, detached signatures, citation file, localisation, AI policy, Discussions) are not suggested as work.
2. **Say what you skipped.** Every overkill item appears in the report's last section with the reason, so the owner knows it was considered.
3. **Conditions move a rating.** The checklist notes where a condition flips it: CONTRIBUTING becomes essential when you accept pull requests; a code of conduct becomes recommended when you open Discussions; a notarized build is essential for any macOS app shipped outside the App Store; a privacy statement is essential when the app touches the network or sensitive permissions; screenshots are essential for anything with a UI, a script or plugin included, and not applicable without one; the rerun of jobs that found no runner is rated for projects on hosted macOS runners and is not applicable without them; a shipped `.app` always has an icon, so only its originality is rated; the package form follows the artefact (a cask or `.dmg` for a `.app`, a formula for a CLI or a script another app loads).
4. **Count the project's own constraints.** A release built and signed on the maintainer's Mac cannot carry a GitHub build attestation. Say so, rate the item as not reachable until the build moves to CI, and look at the equivalent trust the project already has (Developer ID, notarization, an EdDSA-signed update feed).

## The matrix

Ratings come from the [checklist](../playbook/09-checklist.md). Counts: solo app 15 essential, 24 recommended, 14 overkill; library 17, 23, 8 (5 not applicable); CLI 13, 29, 11; large project 28, 23, 2.

| Item | Solo app | Library | CLI | Large project |
|---|---|---|---|---|
| **Files and templates** | | | | |
| [OS-01](../playbook/09-checklist.md#os-01) LICENSE file | E | E | E | E |
| [OS-02](../playbook/09-checklist.md#os-02) README, docs/ and FAQ | E | E | E | E |
| [OS-03](../playbook/09-checklist.md#os-03) CONTRIBUTING | R | E | R | E |
| [OS-04](../playbook/09-checklist.md#os-04) Code of conduct | O | R | R | E |
| [OS-05](../playbook/09-checklist.md#os-05) SECURITY.md | E | E | E | E |
| [OS-06](../playbook/09-checklist.md#os-06) Release notes for every release | E | E | E | E |
| [OS-07](../playbook/09-checklist.md#os-07) CHANGELOG.md | R | E | R | R |
| [OS-08](../playbook/09-checklist.md#os-08) Issue forms and config.yml | R | R | R | E |
| [OS-09](../playbook/09-checklist.md#os-09) Pull request template | O | R | R | E |
| [OS-10](../playbook/09-checklist.md#os-10) CODEOWNERS | O | O | O | E |
| [OS-11](../playbook/09-checklist.md#os-11) FUNDING.yml and the Sponsor button | R | R | R | R |
| [OS-12](../playbook/09-checklist.md#os-12) CITATION.cff | O | R | O | O |
| [OS-13](../playbook/09-checklist.md#os-13) Governance and maintainers file | O | R | O | E |
| [OS-14](../playbook/09-checklist.md#os-14) Where to ask questions | R | R | R | E |
| **Repository settings and security features** | | | | |
| [OS-15](../playbook/09-checklist.md#os-15) Description, topics and website | E | E | E | E |
| [OS-16](../playbook/09-checklist.md#os-16) Social preview image | R | O | O | O |
| [OS-17](../playbook/09-checklist.md#os-17) Discussions | O | R | R | R |
| [OS-18](../playbook/09-checklist.md#os-18) Labels for contributors | R | R | R | E |
| [OS-19](../playbook/09-checklist.md#os-19) Private vulnerability reporting | E | E | E | R |
| [OS-20](../playbook/09-checklist.md#os-20) Dependabot alerts and security updates | E | E | E | E |
| [OS-21](../playbook/09-checklist.md#os-21) Dependency version updates | R | E | R | E |
| [OS-22](../playbook/09-checklist.md#os-22) Secret scanning and push protection | E | E | E | E |
| [OS-23](../playbook/09-checklist.md#os-23) Code scanning (CodeQL) | R | E | R | E |
| [OS-24](../playbook/09-checklist.md#os-24) Branch protection or a ruleset requiring CI | R | E | R | E |
| [OS-25](../playbook/09-checklist.md#os-25) GitHub community profile | R | R | R | R |
| **CI and supply chain** | | | | |
| [OS-26](../playbook/09-checklist.md#os-26) Tests and build run on pull requests | E | E | E | E |
| [OS-27](../playbook/09-checklist.md#os-27) Least-privilege workflow permissions | E | E | E | E |
| [OS-28](../playbook/09-checklist.md#os-28) Actions pinned to commit SHAs | R | R | R | E |
| [OS-29](../playbook/09-checklist.md#os-29) OpenSSF Scorecard | O | R | O | R |
| [OS-30](../playbook/09-checklist.md#os-30) OpenSSF Best Practices badge | O | R | O | R |
| [OS-31](../playbook/09-checklist.md#os-31) Checksums for release assets | R | O | E | E |
| [OS-32](../playbook/09-checklist.md#os-32) Build provenance attestations | R | R | R | E |
| [OS-33](../playbook/09-checklist.md#os-33) Signed release artifacts (GPG, cosign, minisign) | O | R | R | E |
| [OS-34](../playbook/09-checklist.md#os-34) SBOM | O | O | O | R |
| [OS-35](../playbook/09-checklist.md#os-35) Reproducible builds | O | O | O | R |
| [OS-36](../playbook/09-checklist.md#os-36) Notarization of macOS builds | E | - | R | R |
| [OS-37](../playbook/09-checklist.md#os-37) Immutable releases | R | R | R | R |
| [OS-53](../playbook/09-checklist.md#os-53) Reruns jobs that found no runner (hosted macOS) | R | R | R | R |
| **Releases and distribution** | | | | |
| [OS-38](../playbook/09-checklist.md#os-38) Versioning scheme and tags | E | E | E | E |
| [OS-39](../playbook/09-checklist.md#os-39) Package manager in the right form | R | E | E | R |
| [OS-40](../playbook/09-checklist.md#os-40) Update channel | E | - | R | R |
| [OS-41](../playbook/09-checklist.md#os-41) Release runbook | R | R | R | E |
| **Community and sustainability** | | | | |
| [OS-42](../playbook/09-checklist.md#os-42) Issue and report response | R | R | R | E |
| [OS-43](../playbook/09-checklist.md#os-43) Stale issue handling | O | R | R | R |
| [OS-44](../playbook/09-checklist.md#os-44) Bus factor and continuity | R | R | R | E |
| [OS-45](../playbook/09-checklist.md#os-45) Privacy statement | E | - | R | R |
| [OS-46](../playbook/09-checklist.md#os-46) Localisation | O | O | O | R |
| [OS-47](../playbook/09-checklist.md#os-47) Accessibility | R | - | O | R |
| [OS-48](../playbook/09-checklist.md#os-48) Project status stated | R | R | R | R |
| [OS-49](../playbook/09-checklist.md#os-49) Policy on AI-assisted reports and pull requests | O | R | R | R |
| **Presentation** | | | | |
| [OS-50](../playbook/09-checklist.md#os-50) Project icon or logo | R | O | O | R |
| [OS-51](../playbook/09-checklist.md#os-51) Screenshots or a hero image of the UI | E | - | R | R |
| **Release automation** | | | | |
| [OS-52](../playbook/09-checklist.md#os-52) Release skill (`/build-release`) | R | O | R | R |

## Patterns

**Bad ❌** Reporting 40 missing items for a one-person app with the same weight.

**Good ✅** Report: 3 essential missing, 5 recommended missing, 2 weak, 20 fine, and a list of 14 skipped as overkill.

## Detection

Run [os-audit.py](../playbook/os-audit.py), read its type hints and the absence factor line, and confirm the type by reading the README and the release assets. When two types fit (a CLI with a macOS app), rate each item by the stricter of the two and say so.

## Sources

[Gallery cross-survey numbers](../gallery/00-index.md#cross-survey-numbers), [opensource.guide on governance](https://opensource.guide/leadership-and-governance/) (solo projects are BDFL by default and need little formal governance), [Scorecard Branch-Protection notes](https://github.com/ossf/scorecard/blob/main/docs/checks.md) (requiring review is often infeasible with one active participant).
