# Open Source Project Expert, resource index

Choose the question closest to the task. The [synthesis](../../synthesis/open-source-project.md) maps learning paths; the [decision matrix](../../synthesis/open-source-project-decision-matrix.md) selects a topic from a symptom or a kind of project. To audit a repository start with the [procedure](playbook/08-procedure.md) and the [checklist](playbook/09-checklist.md).

| Topic | Question | Scope |
|---|---|---|
| 01 | [What does a healthy project look like, and who measures it?](foundations/01-what-healthy-means.md) | Community profile, opensource.guide, Scorecard, Best Practices, CHAOSS, TODO Group |
| 02 | [How much does each project type need?](foundations/02-proportion-by-project-type.md) | Solo app, library, CLI, large project; the E/R/O matrix |
| 03 | [Which repository files does a project need?](by-area/03-files-and-templates.md) | LICENSE, CONTRIBUTING, SECURITY, templates, CODEOWNERS, FUNDING, CITATION |
| 04 | [Which settings and security features should be on?](by-area/04-repo-settings-and-security.md) | Topics, social preview, icon, screenshots, Discussions, labels, reporting, Dependabot, scanning, branch rules |
| 05 | [How much CI and supply-chain hardening is enough?](by-area/05-ci-and-supply-chain.md) | Tests, token permissions, SHA pins, attestations, Scorecard, immutable releases |
| 06 | [How should a project release, sign and distribute?](by-area/06-releases-and-distribution.md) | Versioning, notes, notarization, Homebrew cask or formula, Sparkle, checksums |
| 07 | [How does a project stay answerable and sustainable?](by-area/07-community-and-sustainability.md) | Response time, stale, bus factor, privacy, funding, AI policy |
| 08 | [How do I audit a repository?](playbook/08-procedure.md) | Collector, buckets, report template, offer to apply |
| 09 | [Does this repository pass?](playbook/09-checklist.md) | OS-01 to OS-51 with ratings per project type |
| 10 | [What did the audit of mac-fans find?](playbook/10-worked-example-mac-fans.md) | Worked example |
| S | [The collector script](playbook/os-audit.py) | Read-only facts in one pass |
| G | [Which repository did what?](gallery/00-index.md) | 18 entries |

## Sources

S1 to S24 were fetched or queried on 2026-12-07; S25 to S33 were fetched on 2026-12-09, when S12 was read again. Pages that could not be read in full are flagged. The 18 gallery repositories were read with `gh api` (REST and GraphQL, read-only, `GH_CONFIG_DIR=~/.config/gh-personal`), the OpenSSF Scorecard public API and Homebrew's formulae API on the same day.

| Id | Source | URL | Date |
|---|---|---|---|
| S1 | GitHub Docs, About community profiles for public repositories | https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/about-community-profiles-for-public-repositories | 2026-12-07 |
| S2 | opensource.guide, Starting an open source project | https://opensource.guide/starting-a-project/ | 2026-12-07 |
| S3 | opensource.guide, Leadership and governance | https://opensource.guide/leadership-and-governance/ | 2026-12-07 |
| S4 | opensource.guide, Best practices for maintainers | https://opensource.guide/best-practices/ | 2026-12-07 |
| S5 | OpenSSF Scorecard, checks documentation | https://github.com/ossf/scorecard/blob/main/docs/checks.md | 2026-12-07 |
| S6 | OpenSSF Best Practices badge, passing-level criteria | https://www.bestpractices.dev/en/criteria/0 | 2026-12-07 |
| S7 | CHAOSS metric, Time to First Response | https://chaoss.community/kb/metric-time-to-first-response/ | 2026-12-07 |
| S8 | CHAOSS metric, Contributor Absence Factor (formerly Bus Factor) | https://chaoss.community/kb/metric-bus-factor/ | 2026-12-07 |
| S9 | TODO Group guides (starting and shutting down a project) | https://todogroup.org/guides/ | 2026-12-07 |
| S10 | GitHub Docs, Securing your repository | https://docs.github.com/en/code-security/getting-started/securing-your-repository | 2026-12-07 |
| S11 | GitHub Docs, Creating a default community health file | https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file | 2026-12-07 |
| S12 | GitHub Docs, Customizing your repository's social media preview | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview | 2026-12-07, re-read 2026-12-09 |
| S13 | GitHub Docs, Immutable releases | https://docs.github.com/en/code-security/supply-chain-security/understanding-your-software-supply-chain/immutable-releases | 2026-12-07 |
| S14 | GitHub Docs, About CITATION files | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files | 2026-12-07 |
| S15 | GitHub Docs, Displaying a sponsor button in your repository | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/displaying-a-sponsor-button-in-your-repository | 2026-12-07 |
| S16 | GitHub Docs, About rulesets | https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets | 2026-12-07 |
| S17 | GitHub Docs, Using artifact attestations to establish provenance for builds | https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations/using-artifact-attestations-to-establish-provenance-for-builds | 2026-12-07 |
| S18 | Homebrew Docs, Acceptable Casks | https://docs.brew.sh/Acceptable-Casks | 2026-12-07 |
| S19 | Homebrew 6.0.0 release notes | https://brew.sh/2026/06/11/homebrew-6.0.0/ | 2026-12-07 |
| S20 | Homebrew 5.0.0 release notes (found by search, not fetched) | https://brew.sh/2025/11/12/homebrew-5.0.0 | 2026-12-07 |
| S21 | Apple, Notarizing macOS software before distribution (page body not retrievable; workflow from Apple's documented steps) | https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution | 2026-12-07 |
| S22 | Keep a Changelog 1.1.0 | https://keepachangelog.com/en/1.1.0/ | 2026-12-07 |
| S23 | GitHub Docs, Finding ways to contribute to open source on GitHub | https://docs.github.com/en/get-started/exploring-projects-on-github/finding-ways-to-contribute-to-open-source-on-github | 2026-12-07 |
| S24 | Daniel Stenberg, the end of the curl bug bounty (2026-01-26, found by search) | https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/ | 2026-12-07 |
| S25 | Homebrew Docs, Formula Cookbook (formula and cask defined, `libexec`, caveats, build and post-install sandbox) | https://docs.brew.sh/Formula-Cookbook | 2026-12-09 |
| S26 | Homebrew Docs, Acceptable Formulae (`.app` output not eligible, immutable tag, SHA-256) | https://docs.brew.sh/Acceptable-Formulae | 2026-12-09 |
| S27 | Homebrew Docs, How to Create and Maintain a Tap | https://docs.brew.sh/How-to-Create-and-Maintain-a-Tap | 2026-12-09 |
| S28 | Homebrew Docs, Cask Cookbook (`app`, `binary`, `caveats` stanzas) | https://docs.brew.sh/Cask-Cookbook | 2026-12-09 |
| S29 | Homebrew Docs, brew livecheck | https://docs.brew.sh/Brew-Livecheck | 2026-12-09 |
| S30 | Homebrew Docs, manpage (`tap-new`, `audit --strict --online`) | https://docs.brew.sh/Manpage | 2026-12-09 |
| S31 | GitHub Docs, Downloading source code archives (archive byte layout may change; releases recommended) | https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives | 2026-12-09 |
| S32 | GitHub Changelog, Specify theme context for images in Markdown (GA, 2022-08-15) | https://github.blog/changelog/2022-08-15-specify-theme-context-for-images-in-markdown-ga | 2026-12-09 |
| S33 | Apple, App Store Review Guidelines, 4.1(c) copycats and 5.2.1 intellectual property | https://developer.apple.com/app-store/review/guidelines/ | 2026-12-09 |
| G | Gallery repositories, see [index](gallery/00-index.md) | https://github.com/ (per entry) | 2026-12-07 |

Notes on reliability: the rulesets page, as summarised, names Team and Enterprise plans and does not address public repositories on the Free plan; rulesets were observed on public repositories of personal accounts (AeroSpace, whose owner type is User), so the panel states only that observation. The Apple notarization page body was not retrievable. The Homebrew 5.0.0 date was seen in a search result and the 6.0.0 notes were fetched. S25 to S28 were read in their Markdown source in Homebrew/brew `docs/` as well as on docs.brew.sh. No Homebrew page states a rule about `$HOME` in those words; the formula guidance rests on S25's sandbox text. The GitHub Docs page on Markdown syntax says only that `<picture>` is supported, so the theme behaviour is cited from S32. The Scorecard checks list has 20 checks as fetched; the page's own text about the Signed-Releases window was inconsistent (five or thirty releases).
