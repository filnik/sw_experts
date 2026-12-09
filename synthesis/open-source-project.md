# Open Source Project Expert

Use this panel to audit a repository against what a healthy open source project has: the files GitHub reads, the settings no file shows, CI and supply-chain hygiene, releases and distribution, and the community habits that keep it answerable. It rates 51 items by project type (solo app, library, CLI, large project) so a one-person app is never pushed toward the machinery of a foundation project. The [resource index](../experts/open-source/resource-index.md) covers 10 topics, 18 surveyed repositories and 33 standards or documentation pages, read on 2026-12-07 and 2026-12-09. For a symptom or task use the [decision matrix](open-source-project-decision-matrix.md). To audit a repository follow the [procedure](../experts/open-source/playbook/08-procedure.md) and the [checklist](../experts/open-source/playbook/09-checklist.md).

The panel's stance, from the survey: the macOS apps with the largest followings (Stats, Rectangle, MonitorControl, AltTab, Maccy) score 3.3 to 5.9 on OpenSSF Scorecard and 37 to 100% on GitHub's community profile, yet reply to issues in hours and ship one fixed-name asset. Process artefacts follow team size, not popularity. The audit therefore reports what is essential for this kind of project and says out loud what it skipped.

## Competency map

| Competency | Read first | Work product |
|---|---|---|
| Know what each standard measures and misses | [What healthy means](../experts/open-source/foundations/01-what-healthy-means.md) | A short list of lenses, never a score to chase |
| Rate by project type | [Proportion](../experts/open-source/foundations/02-proportion-by-project-type.md) | The type, and the E/R/O column to use |
| Files and templates | [Files](../experts/open-source/by-area/03-files-and-templates.md) | LICENSE, SECURITY, CONTRIBUTING, forms, defaults |
| Settings and security features | [Settings](../experts/open-source/by-area/04-repo-settings-and-security.md) | Topics, reporting, Dependabot, scanning, branch rules |
| CI and supply chain | [CI](../experts/open-source/by-area/05-ci-and-supply-chain.md) | Tests on PRs, read-only token, pinned actions, attestations |
| Releases and distribution | [Releases](../experts/open-source/by-area/06-releases-and-distribution.md) | Notarized build, notes, cask, update feed |
| Community and sustainability | [Community](../experts/open-source/by-area/07-community-and-sustainability.md) | Response expectation, continuity, privacy statement |
| Run an audit | [Procedure](../experts/open-source/playbook/08-procedure.md) · [collector](../experts/open-source/playbook/os-audit.py) | A bucketed report with one fix per line |
| See one done | [mac-fans example](../experts/open-source/playbook/10-worked-example-mac-fans.md) | A real audit of a solo macOS app |

## Learning paths

- **Audit my repo.** Read [proportion](../experts/open-source/foundations/02-proportion-by-project-type.md), run the [collector](../experts/open-source/playbook/os-audit.py) in an agent, rate the facts against the [checklist](../experts/open-source/playbook/09-checklist.md), and return the five buckets. Skim the [mac-fans example](../experts/open-source/playbook/10-worked-example-mac-fans.md) for the expected size and tone.
- **Prepare a macOS app for a public launch.** Check [OS-01](../experts/open-source/playbook/09-checklist.md#os-01), [OS-05](../experts/open-source/playbook/09-checklist.md#os-05), [OS-19](../experts/open-source/playbook/09-checklist.md#os-19), [OS-36](../experts/open-source/playbook/09-checklist.md#os-36), [OS-40](../experts/open-source/playbook/09-checklist.md#os-40), [OS-51](../experts/open-source/playbook/09-checklist.md#os-51) first, then the README through readme-expert. Read the [releases topic](../experts/open-source/by-area/06-releases-and-distribution.md) and the [Stats](../experts/open-source/gallery/exelban-stats.md) and [Rectangle](../experts/open-source/gallery/rectangle.md) entries.
- **Harden the supply chain of a small project.** Follow [CI and supply chain](../experts/open-source/by-area/05-ci-and-supply-chain.md) in this order: tests on PRs, read-only token, Dependabot for actions, SHA pins, CodeQL, then attestations and immutable releases if the build is in CI.
- **Decide what to skip.** Open the [matrix](../experts/open-source/foundations/02-proportion-by-project-type.md#the-matrix) and the [Homebrew](../experts/open-source/gallery/homebrew-brew.md) and [curl](../experts/open-source/gallery/curl.md) entries to see what a large project does that a one-person app should not copy.
- **Take over or retire a project.** [Community](../experts/open-source/by-area/07-community-and-sustainability.md) (continuity, status), [OS-44](../experts/open-source/playbook/09-checklist.md#os-44) and [OS-48](../experts/open-source/playbook/09-checklist.md#os-48); the [smcFanControl](../experts/open-source/gallery/smcfancontrol.md) entry shows the dormant case.

## Routing boundaries

This panel audits the project around the code. The README, `docs/` and FAQ belong to the [README panel](readme-expert.md), which the audit calls for those items. Threat models, privileged-helper hardening, signing and release verification, leak scans of history belong to the [Security panel](security-expert.md). A landing page belongs to the [UX/UI panel](ux-ui-expert.md). The audit never changes settings or files unless the owner asks, and never commits.
