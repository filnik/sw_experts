# Open-source project checklist

> **Category** · Playbook | **Stack** · Any GitHub project | **Lifetime** · Launch to retirement | **Checked** · 2026-12-09

## Profile

A reviewer can establish by reading the repository, running `gh api` read-only and, for a macOS app, looking at the release assets, whether each item below passes. OS-01 to OS-53 each state one obligation. The rating is per project type (see [proportion](../foundations/02-proportion-by-project-type.md)): **E** essential, **R** recommended, **O** overkill (skip, and say so), **-** not applicable. Severity is how much a missing item hurts users or the project when it applies.

## Patterns

**Bad ❌** A review that says the repo needs more files.

**Good ✅** A review that names the item, the evidence, the rating for this kind of project and the one-line fix.

~~~markdown
**OS-19 · essential missing · High · Settings, Code security**
Private vulnerability reporting is off, but SECURITY.md sends reporters to an advisory link that then does not work.
Fix: gh api -X PUT repos/OWNER/REPO/private-vulnerability-reporting   (ask first)
~~~

## Detection

### Static

Run `os-audit.py` ([script](os-audit.py)) once; it prints the facts for most items in one pass and writes nothing. Read the files it flags. Every `gh` call is a GET (or one GraphQL query). Set `GH_CONFIG_DIR` when the token lives in a non-default config.

### Dynamic

Install from the published release on a clean account (Gatekeeper, update check, uninstall), open a throwaway issue form, and read the latest release page as a stranger. These settle OS-06, OS-08, OS-36, OS-39 and OS-40. View the README in light and dark for OS-51.

## How to apply

1. **Detect the type** (solo app, library, CLI, large) with the [procedure](08-procedure.md).
2. **Run the script**, then record PASS, WEAK, MISSING, OPEN or SKIP per item, with the file or setting as evidence.
3. **Bucket**: essential missing, recommended missing, present but weak, present and fine, overkill (skip).
4. **One finding per root cause**; order by severity, then by cost.
5. **Do not apply** anything until the owner says so; the README goes to readme-expert.

### Checks


### Files and templates

<a id="os-01"></a>

#### OS-01 · LICENSE file

**High** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** `LICENSE`, `LICENSE.md` or `COPYING` in the root; `gh api repos/OWNER/REPO --jq .license.spdx_id`.
- **Why.** Without a license nobody may legally use, modify or ship the code. opensource.guide says a launch must include one; the Best Practices badge requires a FLOSS license posted in the repository; Scorecard's License check looks for the file.
- **Fix.** Pick an OSI license (choosealicense.com), commit the unmodified text as `LICENSE`. A custom or modified text shows as NOASSERTION or Other in the API (Rectangle, curl): fine if deliberate, but say why in the README.
- **Seen.** All 18 surveyed repos have one. Plash reports no license to the API.
- **Note.** Check the license is compatible with bundled dependencies (Sparkle is MIT, SMC code may carry its own license).
- **Sources.** [S2](../resource-index.md#sources), [S5](../resource-index.md#sources), [S6](../resource-index.md#sources)

<a id="os-02"></a>

#### OS-02 · README, docs/ and FAQ

**High** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** `README.md`, `docs/`, `docs/FAQ.md`.
- **Why.** The README is the first screen of the product; the FAQ is the support desk. The Best Practices badge needs a website or page that says what the software does, how to get it, how to give feedback and how to contribute.
- **Fix.** Do not fix here. Hand the whole job to the readme-expert skill: `/readme-expert` (checks RM-01 to RM-36). This audit only records whether the files exist.
- **Seen.** All 18 have a README. Only the readme-expert gallery covers their quality.
- **Delegate.** readme-expert
- **Sources.** [S6](../resource-index.md#sources)

<a id="os-03"></a>

#### OS-03 · CONTRIBUTING

**Medium** · Solo app **R** · Library **E** · CLI **R** · Large project **E**

- **Check.** `CONTRIBUTING.md` in the root, `.github/` or `docs/`.
- **Why.** GitHub surfaces it on new issue and PR pages. It sets expectations: what is welcome, how to build and test, who reviews and how long it takes. opensource.guide's maintainer advice asks it to state review criteria, accepted contribution types and your time commitment. A solo maintainer who does not want drive-by PRs should say so there or in the README (Stats does, in its README).
- **Fix.** Five to twenty lines: how to build, how to run the tests, what a PR must pass, what you will not merge, and how fast to expect an answer. Say that the project has one maintainer if it does.
- **Seen.** GitHub's community profile reports one for 6 of 10 macOS apps (Plash and Gifski inherit the owner's account-level file), all 3 CLIs, all 4 large projects, Flask. Stats, MonitorControl, Ice and smcFanControl have none.
- **Note.** Essential when you accept pull requests; recommended otherwise.
- **Sources.** [S1](../resource-index.md#sources), [S4](../resource-index.md#sources), [S11](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-04"></a>

#### OS-04 · Code of conduct

**Low** · Solo app **O** · Library **R** · CLI **R** · Large project **E**

- **Check.** `CODE_OF_CONDUCT.md` in the root, `.github/` or `docs/`; `gh api repos/OWNER/REPO/community/profile --jq .files.code_of_conduct`.
- **Why.** opensource.guide lists it among the four launch files; GitHub's community profile counts it. For a project with one maintainer and no discussion space it is ritual, with no enforcement behind it. It matters once strangers talk to each other (Discussions, many contributors).
- **Fix.** Adopt the Contributor Covenant text unchanged, name a real contact address, and put it once in an account-level `.github` repository so every repo inherits it.
- **Seen.** 4 of 10 macOS apps (Rectangle, Ice, Plash, Gifski), 1 of 3 CLIs, all 4 large projects, Flask. Stats (44k stars) and Maccy have none.
- **Note.** Skip for a solo app that has no Discussions. Add when you open Discussions or take regular outside contributions.
- **Sources.** [S1](../resource-index.md#sources), [S2](../resource-index.md#sources), [S11](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-05"></a>

#### OS-05 · SECURITY.md

**High** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** `SECURITY.md` in the root, `.github/` or `docs/`; Scorecard check Security-Policy.
- **Why.** It tells a researcher where to send a finding instead of a public issue. Scorecard rates it Medium risk; the Best Practices badge requires a published vulnerability-reporting process and a first response within 14 days. For an app with a privileged helper it is the most important file after the license.
- **Fix.** State: how to report (private advisory link or address), supported versions, the response time you can honestly promise, what is in and out of scope. Rectangle's is the model for a one-person app. For depth (threat model, helper hardening) route to security-expert.
- **Seen.** Present in 1 of 10 macOS apps as a file (Rectangle), 2 of 3 CLIs, all 4 large projects, Flask. Stats has private reporting switched on but no file.
- **Delegate.** security-expert (depth only)
- **Sources.** [S5](../resource-index.md#sources), [S6](../resource-index.md#sources), [S10](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-06"></a>

#### OS-06 · Release notes for every release

**High** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** `gh release list --limit 10` then `gh release view TAG --json body`.
- **Why.** The Best Practices badge needs human-readable release notes per version (not a raw git log) that name fixed known vulnerabilities. Users decide whether to update from them; Sparkle shows them in the update dialog.
- **Fix.** Write the notes when you cut the release: what changed for the user, grouped. Add the CVE or advisory id to any security fix.
- **Seen.** The latest release carries a non-empty body in 17 of 18 surveyed repos (Plash's catch-all `older-releases` tag has none). Stats groups its notes under Bug fixes with issue numbers.
- **Sources.** [S6](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-07"></a>

#### OS-07 · CHANGELOG.md

**Low** · Solo app **R** · Library **E** · CLI **R** · Large project **R**

- **Check.** `CHANGELOG.md`, `CHANGES.md` or `HISTORY.md` in the root.
- **Why.** A file travels with the clone and the source archive, which GitHub Releases do not. Keep a Changelog: newest first, ISO dates, Added/Changed/Deprecated/Removed/Fixed/Security, an Unreleased section, and say whether you follow Semantic Versioning.
- **Fix.** Start from the Keep a Changelog layout; link it from the releases page. If release notes already live on GitHub Releases, one file that points there is enough.
- **Seen.** Only 1 of 10 macOS apps keeps one (AltTab); ripgrep, bat, Brew, curl, Kubernetes, Flask do.
- **Note.** Libraries should keep one: consumers read it before upgrading.
- **Sources.** [S22](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-08"></a>

#### OS-08 · Issue forms and config.yml

**Medium** · Solo app **R** · Library **R** · CLI **R** · Large project **E**

- **Check.** `.github/ISSUE_TEMPLATE/*.yml` and `config.yml`; list the folder, do not trust the community profile field.
- **Why.** Forms make reporters give version, OS and steps. `config.yml` can turn blank issues off and add contact links (security advisory, FAQ, Discussions). Stats wires the form to its FAQ with a required checkbox. A form needs `name`, `description` and `body` to be valid.
- **Fix.** One bug form with required fields (app version, macOS version, steps, logs) and a `config.yml` linking the security advisory page and the FAQ. Keep blank issues on only if something (an in-app Report a Problem button) needs them.
- **Seen.** Forms (.yml) in 5 of 10 macOS apps, 1 of 3 CLIs, 3 of 4 large projects. In this survey the REST field `issue_template` of the community profile was false for every repo, including ones with forms: do not use it.
- **Sources.** [S1](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-09"></a>

#### OS-09 · Pull request template

**Low** · Solo app **O** · Library **R** · CLI **R** · Large project **E**

- **Check.** `.github/PULL_REQUEST_TEMPLATE.md`.
- **Why.** Prompts for the test run and the linked issue. Useful only when you receive PRs.
- **Fix.** Five lines: what and why, how tested, linked issue. Skip it if you do not take outside PRs.
- **Seen.** 2 of 10 macOS apps, 1 of 3 CLIs, all 4 large projects, Flask.
- **Sources.** [S1](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-10"></a>

#### OS-10 · CODEOWNERS

**Low** · Solo app **O** · Library **O** · CLI **O** · Large project **E**

- **Check.** `.github/CODEOWNERS`.
- **Why.** Auto-requests review from the owners of a path and, with branch rules, can require it. With one maintainer it assigns everything to the same person.
- **Fix.** Add it when two or more people own different areas. Pair it with a rule that requires code-owner review.
- **Seen.** 0 of 10 macOS apps, 1 of 3 CLIs (cli/cli), all 4 large projects.
- **Sources.** [S5](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-11"></a>

#### OS-11 · FUNDING.yml and the Sponsor button

**Low** · Solo app **R** · Library **R** · CLI **R** · Large project **R**

- **Check.** `.github/FUNDING.yml`; `gh api graphql` field `hasSponsorshipsEnabled`; a donate badge under the README's description and a donate line in its support or contributing section.
- **Why.** The file adds a Sponsor button, but only in the repository header; README readers see a donate badge and line instead. Keys: github, patreon, ko_fi, open_collective, buy_me_a_coffee, liberapay, polar, thanks_dev, tidelift, community_bridge, issuehunt, up to four custom URLs. The `github` key lists accounts enrolled in GitHub Sponsors, and the repository's Sponsorships feature must be on.
- **Fix.** List every real channel in the file and turn on Settings › General › Features › Sponsorships. If the GitHub Sponsors profile is still pending, keep the custom link now and add `github: USERNAME` when it is approved. In the README, put one badge on its own line right under the one-sentence description, `[![Donate with PayPal](https://img.shields.io/badge/Donate-PayPal-0070BA?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/USER)`, and one line in the support or contributing section: "NAME is free; if it helps you, you can [donate with PayPal](URL), any amount." Nothing larger: no sponsor logos or banners.
- **Seen.** GitHub shows funding links on 9 of 10 macOS apps (7 with their own file; Plash and Gifski inherit the owner's), ripgrep and bat, curl, Brew and Flask. VS Code, Kubernetes and cli/cli show none. Ice also puts a Buy Me a Coffee button in its README; Stats removed its sponsor block.
- **Sources.** [S15](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-12"></a>

#### OS-12 · CITATION.cff

**Low** · Solo app **O** · Library **R** · CLI **O** · Large project **O**

- **Check.** `CITATION.cff` in the root.
- **Why.** GitHub shows a Cite this repository widget (APA and BibTeX). Relevant for research software and libraries that papers cite.
- **Fix.** Generate with the cffinit tool or write the short YAML by hand. Skip for an app or CLI nobody cites.
- **Seen.** None of the 18 surveyed repos has one.
- **Note.** Recommended only for research or scientific libraries.
- **Sources.** [S14](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-13"></a>

#### OS-13 · Governance and maintainers file

**Low** · Solo app **O** · Library **R** · CLI **O** · Large project **E**

- **Check.** `GOVERNANCE.md`, `MAINTAINERS`, `OWNERS` or a README section.
- **Why.** opensource.guide: solo projects are BDFL by default and need no document; add one when others can earn commit rights, and describe how roles are attained. Kubernetes uses OWNERS files per directory.
- **Fix.** Solo: one sentence in CONTRIBUTING ('one maintainer, decisions are mine'). Multi-maintainer: GOVERNANCE.md with roles, decision rule and how a maintainer is added or removed.
- **Seen.** Kubernetes (OWNERS, OWNERS_ALIASES). None of the macOS apps has one; Gifski keeps a maintaining.md of release chores.
- **Sources.** [S3](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-14"></a>

#### OS-14 · Where to ask questions

**Low** · Solo app **R** · Library **R** · CLI **R** · Large project **E**

- **Check.** `SUPPORT.md`, `config.yml` contact links, Discussions, FAQ.
- **Why.** Questions in the issue tracker bury bugs. GitHub reads `SUPPORT.md` and shows it on the new-issue page.
- **Fix.** Pick one place (FAQ first, then Discussions or a contact link) and link it from `config.yml`.
- **Seen.** Kubernetes has SUPPORT.md. Stats links its FAQ from config.yml.
- **Sources.** [S11](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)


### Repository settings and security features

<a id="os-15"></a>

#### OS-15 · Description, topics and website

**Medium** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** `gh repo view OWNER/REPO --json description,homepageUrl,repositoryTopics`.
- **Why.** These feed GitHub search, topic pages and link previews. The description should equal the README tagline.
- **Fix.** `gh repo edit OWNER/REPO --description '...' --homepage URL --add-topic macos,menubar`. Use the words people search for (platform, category).
- **Seen.** Topics set in 8 of 10 macOS apps (Rectangle and smcFanControl have none); homepage in 9 of 10.
- **Sources.**  and the [gallery](../gallery/00-index.md)

<a id="os-16"></a>

#### OS-16 · Social preview image

**Low** · Solo app **R** · Library **O** · CLI **O** · Large project **O**

- **Check.** GraphQL `usesCustomOpenGraphImage`; Settings, General, Social preview.
- **Why.** The card shown when the link is shared. GitHub recommends 1280x640 px, PNG, JPG or GIF, under 1 MB.
- **Fix.** Upload a 1280x640 image with the icon, name and one line. There is no REST endpoint: upload it by hand.
- **Seen.** 4 of 10 macOS apps (Stats, Rectangle, Plash, Gifski), 2 of 3 CLIs, curl, Flask.
- **Sources.** [S12](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-17"></a>

#### OS-17 · Discussions

**Low** · Solo app **O** · Library **R** · CLI **R** · Large project **R**

- **Check.** `gh repo view OWNER/REPO --json hasDiscussionsEnabled`.
- **Why.** A place for questions and ideas that keeps the tracker for bugs. It is another inbox to read. Stats has none and routes questions to its FAQ.
- **Fix.** Enable when questions regularly land in issues and you will read them. Add category forms in `.github/DISCUSSION_TEMPLATE/`.
- **Seen.** 6 of 10 macOS apps, all 3 CLIs, curl among the large projects.
- **Sources.** [S11](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-18"></a>

#### OS-18 · Labels for contributors

**Low** · Solo app **R** · Library **R** · CLI **R** · Large project **E**

- **Check.** `gh label list --repo OWNER/REPO`.
- **Why.** `good first issue` and `help wanted` are what GitHub's docs name for newcomers; opensource.guide asks maintainers to label beginner-friendly issues. GitHub creates both in a new repository. Useful only if you want contributors.
- **Fix.** Keep the two defaults and apply them honestly. Delete them if you do not take outside PRs, rather than leaving a promise you will not keep.
- **Seen.** `good first issue` exists in 4 of 10 macOS apps, 2 of 3 CLIs, Brew, Flask.
- **Sources.** [S4](../resource-index.md#sources), [S23](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-19"></a>

#### OS-19 · Private vulnerability reporting

**High** · Solo app **E** · Library **E** · CLI **E** · Large project **R**

- **Check.** `gh api repos/OWNER/REPO/private-vulnerability-reporting --jq .enabled`.
- **Why.** Lets researchers open a private advisory with you; the SECURITY.md link then works. Large projects may use a program instead (cli/cli HackerOne, curl dropped its paid bounty in January 2026).
- **Fix.** `gh api -X PUT repos/OWNER/REPO/private-vulnerability-reporting`, then link `https://github.com/OWNER/REPO/security/advisories/new` from SECURITY.md.
- **Seen.** Enabled on 5 of 10 macOS apps, 1 of 3 CLIs, 1 of 4 large projects, Flask.
- **Sources.** [S10](../resource-index.md#sources), [S24](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-20"></a>

#### OS-20 · Dependabot alerts and security updates

**High** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** GraphQL `hasVulnerabilityAlertsEnabled` (os-audit.py prints it); `gh api repos/OWNER/REPO/vulnerability-alerts -i` (204 means on, needs admin); `security_and_analysis.dependabot_security_updates`.
- **Why.** Free on public repositories. Alerts name a vulnerable dependency; security updates open the PR that fixes it.
- **Fix.** `gh api -X PUT repos/OWNER/REPO/vulnerability-alerts` and `gh api -X PUT repos/OWNER/REPO/automated-security-fixes`.
- **Seen.** The GraphQL field `hasVulnerabilityAlertsEnabled` was readable on a repo the token does not own (Stats: true); the security_and_analysis block was not.
- **Sources.** [S10](../resource-index.md#sources)

<a id="os-21"></a>

#### OS-21 · Dependency version updates

**Medium** · Solo app **R** · Library **E** · CLI **R** · Large project **E**

- **Check.** `.github/dependabot.yml` or `renovate.json`; Scorecard Dependency-Update-Tool.
- **Why.** Keeps libraries and GitHub Actions current, so a fix lands as a small PR instead of a big jump. For an app that embeds an updater (Sparkle) it is the update path for the update path.
- **Fix.** `dependabot.yml` with an ecosystem per manifest plus `github-actions`, weekly or monthly, grouped. Name the file exactly `.github/dependabot.yml`.
- **Seen.** 1 of 10 macOS apps (MonitorControl, whose file is named `.dependabot.yml`), 2 of 3 CLIs, Brew, curl, VS Code.
- **Sources.** [S5](../resource-index.md#sources), [S10](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-22"></a>

#### OS-22 · Secret scanning and push protection

**High** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** `gh api repos/OWNER/REPO --jq .security_and_analysis` (needs admin to read).
- **Why.** Free on public repositories. Push protection blocks the push that carries a token; scanning finds one already there. The Best Practices badge forbids leaked valid credentials in public repos.
- **Fix.** `gh api -X PATCH repos/OWNER/REPO -f 'security_and_analysis[secret_scanning][status]=enabled' -f 'security_and_analysis[secret_scanning_push_protection][status]=enabled'`.
- **Seen.** `security_and_analysis` was not readable without admin on repos the token does not own.
- **Delegate.** security-expert (leak prevention) for the history scan
- **Sources.** [S6](../resource-index.md#sources), [S10](../resource-index.md#sources)

<a id="os-23"></a>

#### OS-23 · Code scanning (CodeQL)

**Medium** · Solo app **R** · Library **E** · CLI **R** · Large project **E**

- **Check.** `.github/workflows/*codeql*`; `gh api repos/OWNER/REPO/code-scanning/analyses?per_page=1`.
- **Why.** Static analysis is a passing-level Best Practices criterion and a Scorecard check (SAST). CodeQL is free for public repositories and covers C/C++, Swift, Go, Rust and more.
- **Fix.** Enable default setup in Settings, Code security, or add `github/codeql-action` with a weekly schedule. Use the `security-and-quality` suite if the noise is acceptable.
- **Seen.** 0 of 10 macOS apps in the survey, cli/cli, Brew, curl, VS Code.
- **Sources.** [S5](../resource-index.md#sources), [S6](../resource-index.md#sources), [S10](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-24"></a>

#### OS-24 · Branch protection or a ruleset requiring CI

**Medium** · Solo app **R** · Library **E** · CLI **R** · Large project **E**

- **Check.** `gh api repos/OWNER/REPO/rules/branches/main`; `gh api repos/OWNER/REPO/branches/main/protection` (admin).
- **Why.** Stops a force-push or a merge with red CI. Scorecard Branch-Protection scores tiers: block force-push and deletion first, then reviews. Its docs note that requiring a review is often infeasible with one active maintainer.
- **Fix.** Solo: require the CI check, block force pushes and deletion, require PRs optional. Team: add one review and code-owner review. Rulesets also work on a personal repository (AeroSpace uses them).
- **Seen.** Default branch protected in 5 of 10 macOS apps, 3 of 3 CLIs, 4 of 4 large projects, Flask; rulesets in AeroSpace, cli/cli, Brew, curl, VS Code, Flask.
- **Sources.** [S5](../resource-index.md#sources), [S16](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-25"></a>

#### OS-25 · GitHub community profile

**Low** · Solo app **R** · Library **R** · CLI **R** · Large project **R**

- **Check.** `gh api repos/OWNER/REPO/community/profile`.
- **Why.** Tracks README, license, contributing, code of conduct and more, and returns a health percentage. It rewards files, not health: Stats (44k stars, 367 releases) scores 42%, and its templates are missed by the API field.
- **Fix.** Run it as a floor. Do not add a file only to raise the number; add it when the rating for your project type says so.
- **Seen.** Health percentages: Stats 42, MonitorControl 37, Ice 57, Maccy 57, Rectangle 100, Brew 100, cli 100, curl 100.
- **Sources.** [S1](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)


### CI and supply chain

<a id="os-26"></a>

#### OS-26 · Tests and build run on pull requests

**High** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** `.github/workflows/*.yml` with `pull_request`; Scorecard CI-Tests.
- **Why.** A change that breaks the build is found before merge. The Best Practices badge needs an automated test suite. Release builds with local signing can stay local; tests should not.
- **Fix.** One workflow on `pull_request` and `push` to main that builds and runs the tests, with a timeout and concurrency cancel. On macOS use a hosted macOS runner.
- **Seen.** No workflow at all in 5 of 10 macOS apps (MonitorControl, Maccy, Plash, Gifski, smcFanControl).
- **Sources.** [S5](../resource-index.md#sources), [S6](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-27"></a>

#### OS-27 · Least-privilege workflow permissions

**High** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** top of each workflow: `permissions:`; `gh api repos/OWNER/REPO/actions/permissions/workflow`; Scorecard Token-Permissions.
- **Why.** A compromised action or step then holds a read-only token. Scorecard rates it High risk: top level `contents: read`, write permissions only on the job that needs them.
- **Fix.** Add `permissions: contents: read` at the top of every workflow; grant `security-events: write`, `attestations: write`, `id-token: write` per job. Set the repository default to read.
- **Seen.** Top-level permissions in all of Brew's 23 workflows; Stats has them in 2 of 6, Ice in 0 of 1.
- **Sources.** [S5](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-28"></a>

#### OS-28 · Actions pinned to commit SHAs

**Medium** · Solo app **R** · Library **R** · CLI **R** · Large project **E**

- **Check.** `rg 'uses:' .github/workflows`; Scorecard Pinned-Dependencies.
- **Why.** A tag can be moved; a SHA cannot. Scorecard counts an action tag as pinned only when it is backed by an immutable release. Pair pins with Dependabot's github-actions ecosystem so they do not rot.
- **Fix.** Pin `uses: owner/action@<40-char sha> # v4.2.2` and let Dependabot raise the update PRs.
- **Seen.** Pinned: Brew 117 of 118 external actions, cli/cli 249 of 251, VS Code 191 of 191, bat and Flask all; the five macOS apps with workflows pin none.
- **Sources.** [S5](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-29"></a>

#### OS-29 · OpenSSF Scorecard

**Low** · Solo app **O** · Library **R** · CLI **O** · Large project **R**

- **Check.** `https://api.securityscorecards.dev/projects/github.com/OWNER/REPO`; a `scorecard` workflow.
- **Why.** 20 automated checks (Binary-Artifacts, Branch-Protection, CI-Tests, CII-Best-Practices, Code-Review, Contributors, Dangerous-Workflow, Dependency-Update-Tool, Fuzzing, License, Maintained, Packaging, Pinned-Dependencies, SAST, SBOM, Security-Policy, Signed-Releases, Token-Permissions, Vulnerabilities, Webhooks). It measures structure. Stats scores 3.3 and Rectangle 5.9 while both are well run; curl scores 7.9 with a dedicated workflow.
- **Fix.** Read the public score once as a checklist; run the action only if you want the badge and the SARIF results.
- **Seen.** macOS apps scored 1.4 to 5.9; CLIs 5.4 to 7.4; large projects 6.9 to 7.9; Flask 7.1 (public API, 2026-11 dates; VS Code's result dates from 2022-08-15).
- **Sources.** [S5](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-30"></a>

#### OS-30 · OpenSSF Best Practices badge

**Low** · Solo app **O** · Library **R** · CLI **O** · Large project **R**

- **Check.** `https://www.bestpractices.dev/projects/ID`; Scorecard CII-Best-Practices.
- **Why.** A self-certified questionnaire in passing, silver and gold levels. The passing level has 67 criteria in six groups (basics, change control, reporting, quality, security, analysis). It is a good to-do list; the badge itself is for projects with downstream users.
- **Fix.** Read the criteria as a checklist. Register only if consumers ask for it. curl scores 10 on the Scorecard check, Kubernetes 5; none of the 10 macOS apps has one.
- **Seen.** curl 10, Kubernetes 5, all others 0.
- **Sources.** [S5](../resource-index.md#sources), [S6](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-31"></a>

#### OS-31 · Checksums for release assets

**Medium** · Solo app **R** · Library **O** · CLI **E** · Large project **E**

- **Check.** release assets: `*.sha256`, `*checksums.txt`; `gh release view TAG --json assets`.
- **Why.** Lets a user verify a download from a mirror or package manager. A notarized, Sparkle-signed app gets integrity from those; a CLI tarball has nothing else. A Homebrew cask holds the DMG's sha256 anyway.
- **Fix.** Publish one `SHA256SUMS` file, or per-asset `.sha256`, from the release job. For a notarized app, putting the hash in the release notes is enough.
- **Seen.** ripgrep (`.sha256` per asset) and cli/cli (`checksums.txt`); none of the 10 macOS apps.
- **Sources.**  and the [gallery](../gallery/00-index.md)

<a id="os-32"></a>

#### OS-32 · Build provenance attestations

**Medium** · Solo app **R** · Library **R** · CLI **R** · Large project **E**

- **Check.** `attest` step in the release workflow; `gh attestation verify FILE -R OWNER/REPO`.
- **Why.** GitHub artifact attestations record where and how an artifact was built (action `actions/attest`, permissions `id-token: write`, `attestations: write`). They need a CI-built release; a build signed on the maintainer's Mac cannot carry one.
- **Fix.** Move the build to a release workflow, add the attest step, document `gh attestation verify` in the README or SECURITY.md. Keep local signing only if you cannot move the keys.
- **Seen.** Workflows with attestation steps: ripgrep, cli/cli, Brew. Scorecard Signed-Releases still scored ripgrep 0: it looks for signature files, not attestations.
- **Sources.** [S5](../resource-index.md#sources), [S17](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-33"></a>

#### OS-33 · Signed release artifacts (GPG, cosign, minisign)

**Low** · Solo app **O** · Library **R** · CLI **R** · Large project **E**

- **Check.** release assets `*.asc`, `*.sig`, `*.minisig`, `*.sigstore.json`, `*.intoto.jsonl`; Scorecard Signed-Releases.
- **Why.** Scorecard rates it High risk and only checks that the files exist. For a macOS app the Developer ID signature plus notarization already is the signature; a detached one adds little.
- **Fix.** Sign tarballs with minisign or cosign and publish the key or identity. Skip for notarized app bundles.
- **Seen.** curl publishes `.asc` for every tarball. None of the 10 macOS apps does.
- **Sources.** [S5](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-34"></a>

#### OS-34 · SBOM

**Low** · Solo app **O** · Library **O** · CLI **O** · Large project **R**

- **Check.** a workflow that emits SPDX or CycloneDX; Scorecard SBOM.
- **Why.** Lists components for people who must audit dependencies (companies, distributions). Brew generates one in its own workflow.
- **Fix.** Add an SBOM generation step to the release job; attach the file.
- **Seen.** Brew has an `sbom.yml` workflow.
- **Sources.** [S5](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-35"></a>

#### OS-35 · Reproducible builds

**Low** · Solo app **O** · Library **O** · CLI **O** · Large project **R**

- **Check.** docs and build scripts.
- **Why.** Lets anyone rebuild bit for bit. High cost, relevant for security-critical infrastructure.
- **Fix.** Do not chase it for an app or small CLI. Document a pinned toolchain instead.
- **Seen.** Not surveyed.
- **Note.** No claim about any surveyed repo is made.

<a id="os-36"></a>

#### OS-36 · Notarization of macOS builds

**High** · Solo app **E** · Library **-** · CLI **R** · Large project **R**

- **Check.** release script or workflow: `codesign --options runtime --timestamp`, `xcrun notarytool submit --wait`, `xcrun stapler staple`, `spctl --assess`.
- **Why.** Outside the App Store Gatekeeper wants a Developer ID signature and notarization; unsigned or un-notarized software is blocked or warned about. Homebrew's cask policy says a cask must not need Gatekeeper bypassed, and casks failing Gatekeeper checks were announced for disabling in September 2026.
- **Fix.** Sign with Developer ID and hardened runtime, notarize with `notarytool`, staple the ticket to the DMG, verify with `spctl`. Keep the credentials in a keychain profile or CI secrets; document the steps in a RELEASE runbook.
- **Seen.** Notarization steps appear in the public workflows of Stats, AltTab, Brew and cli/cli; the public workflows of Rectangle, Ice and AeroSpace and the repos of MonitorControl and Maccy (no workflows) show none, so their release builds happen elsewhere or were not found.
- **Sources.** [S18](../resource-index.md#sources), [S19](../resource-index.md#sources), [S21](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-37"></a>

#### OS-37 · Immutable releases

**Low** · Solo app **R** · Library **R** · CLI **R** · Large project **R**

- **Check.** `gh api repos/OWNER/REPO/releases/latest --jq .immutable`.
- **Why.** After publication the tag and the assets cannot be changed or deleted, and a release attestation is generated. Notes, title and latest flag stay editable. A tag name cannot be reused.
- **Fix.** Enable in the repository settings. Attach every asset to a draft first, then publish; do not plan to patch assets afterwards. An update feed that points at release assets benefits most.
- **Seen.** Latest release immutable: Brew, cli/cli, curl. Not ripgrep.
- **Note.** Check the release process does not upload assets after publishing.
- **Sources.** [S13](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)


<a id="os-53"></a>

#### OS-53 · Reruns jobs that found no runner (hosted macOS)

**Low** · Solo app **R** · Library **R** · CLI **R** · Large project **R**

- **Check.** Applies only when a workflow runs on a GitHub-hosted macOS runner (`runs-on: macos-*`); not applicable without macOS runners (rate it `-`). A workflow on `workflow_run` that reruns the cancelled jobs of the macOS workflows (`gh run rerun RUN --failed`, or the rerun API). In cancelled runs, the annotation "The job was not acquired by Runner of type hosted even after multiple attempts": `gh api repos/OWNER/REPO/check-runs/ID/annotations --jq '.[].message'`.
- **Why.** GitHub sometimes finds no free Apple Silicon runner and cancels the job after a long wait with zero steps run. It looks like a failure on main and in the badge although nothing was tested. The arm64 pool is shared, so a newer image (`macos-26` for `macos-15`) is not the fix. A watcher on Linux has no queue.
- **Fix.** The pattern of filnik/mac-fans, `.github/workflows/retry.yml`: a Linux job on `workflow_run` of the macOS workflows that reads each job's annotations, reruns the jobs that found no runner (up to 3 attempts), and opens or comments an issue only on a real failure on main or on 3 attempts without a Mac, closing it when a later run passes. Keep it safe: top-level permissions `actions: write` and `issues: write` only, no checkout, no `pull_request_target`, branch names and titles passed through `env:` and quoted, a timeout, attempts capped.
- **Seen.** filnik/mac-fans, Dec 2026: macos-26 queued 10 to 15 minutes or found no Mac; `retry.yml` since 2026-12-07. filnik/meet-recorder, 2026-12-24: three attempts on macos-15 were cancelled this way and the fourth passed.
- **Note.** `workflow_run` is not established for GitHub's default-setup CodeQL (its runs have event `dynamic`), so list only the repository's own workflows. This is not about a job that fails for a real reason: that stays a failure.
- **Sources.** The two workflows above

### Releases and distribution

<a id="os-38"></a>

#### OS-38 · Versioning scheme and tags

**Medium** · Solo app **E** · Library **E** · CLI **E** · Large project **E**

- **Check.** `git tag --list`, `gh release list`.
- **Why.** The Best Practices badge needs a unique version identifier per release (SemVer recommended). Users and tools compare versions.
- **Fix.** Pick SemVer or CalVer, tag `vX.Y.Z`, and state it once (CHANGELOG, CONTRIBUTING). Before 1.0 say what may break.
- **Seen.** Stats, Rectangle, bat, cli/cli use `vX.Y.Z`; curl uses `curl-8_23_0` tags; Ice's latest is `0.11.13-dev.2` and Plash publishes one `older-releases` tag.
- **Sources.** [S6](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-39"></a>

#### OS-39 · Package manager in the right form

**Medium** · Solo app **R** · Library **E** · CLI **E** · Large project **R**

- **Check.** `https://formulae.brew.sh/api/cask/NAME.json` and `.../formula/NAME.json`, `brew search NAME`, the tap repo's `Casks/` and `Formula/`; then read the entry: does the form match what the release ships?
- **Why.** One command to install and update is the way most developers install. The form follows the artefact: a cask installs pre-compiled binaries built and signed upstream, a formula builds from upstream sources, and a formula whose main output is a `.app` is not eligible. A personal tap is quick; homebrew-cask has its own acceptance policy (notability, Gatekeeper). Formula sources must be an immutable tag or release archive verified with SHA-256. Libraries live in their registry (PyPI, crates.io, npm).
- **Fix.** Pick the form by artefact. A `.dmg` only for a `.app` bundle, signed and notarized ([OS-36](#os-36)). A cask for apps: own tap first (`OWNER/homebrew-tap`, `Casks/NAME.rb`), `brew audit --cask --strict --online`, `auto_updates true` for Sparkle apps; homebrew-cask when the app is notable and notarized. A formula in the owner's tap for CLIs and scripts, including a plugin or script another app loads: install into `libexec`, link a command into `bin` if there is one, and put the manual link into the host app's folder in `caveats`, because Homebrew installs into its prefix and its build and post-install sandbox refuses writes outside it. Libraries: their registry.
- **Note.** Traps: a formula needs a tagged release, and the `sha256` of GitHub's tag tarball exists only once the tag is pushed: tag, download, hash, then write the formula. Push the tap only after the release, or its CI cannot download the source and `brew livecheck` finds no version. GitHub does not promise a tag tarball's bytes stay the same; on a later mismatch recompute, or attach your own tarball as a release asset. When the host app keeps the old code loaded after `brew upgrade` (an iTerm2 script, an editor plugin), say in `caveats` and the release notes to restart or reload it.
- **Seen.** Casks found on 2026-12-07: stats, rectangle, monitorcontrol, alt-tab, maccy, jordanbaird-ice (all `auto_updates true`), smcfancontrol (no auto_updates). No cask under the repository name for Plash, Gifski and AeroSpace (other tokens or taps not checked). Formulae in homebrew-core on 2026-12-09: ripgrep, bat, gh, curl. filnik/iterm-claude-sidebar on 2026-12-09, a script iTerm2 loads: tag and release v0.1.0 first, then `Formula/iterm-claude-sidebar.rb` in the owner's tap seven minutes later, with the tag tarball's `sha256`, the files in `libexec`, and `caveats` for the AutoLaunch link and the restart after `brew upgrade`.
- **Delegate.** readme-expert (the install line, [RM-06](../../readme/playbook/12-checklist.md#rm-06)); this item checks that the package exists and has the right form.
- **Sources.** [S18](../resource-index.md#sources), [S19](../resource-index.md#sources), [S25](../resource-index.md#sources), [S26](../resource-index.md#sources), [S27](../resource-index.md#sources), [S28](../resource-index.md#sources), [S29](../resource-index.md#sources), [S30](../resource-index.md#sources), [S31](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-40"></a>

#### OS-40 · Update channel

**Medium** · Solo app **E** · Library **-** · CLI **R** · Large project **R**

- **Check.** Sparkle `SUFeedURL` and `appcast.xml`, `brew upgrade`, a self-update command.
- **Why.** An app without an update path strands users on old, possibly vulnerable builds. Sparkle with EdDSA signatures is the common choice; the feed URL is permanent and must outlive the host.
- **Fix.** Sparkle with a feed on a URL you control that redirects to the release asset; keep the EdDSA key backed up. CLIs rely on the package manager.
- **Seen.** `auto_updates true` in the homebrew-cask entries of Stats, Rectangle, MonitorControl, AltTab, Maccy and Ice; Rectangle's SECURITY.md names Sparkle; Stats ships its own updater.
- **Sources.** [S19](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-41"></a>

#### OS-41 · Release runbook

**Low** · Solo app **R** · Library **R** · CLI **R** · Large project **E**

- **Check.** `docs/RELEASE.md`, `RELEASING.md`, `maintaining.md`.
- **Why.** A written release procedure survives a break, a new machine or a second maintainer, and keeps signing steps from living in one head.
- **Fix.** One page: prerequisites, the command, what it checks, how to publish, how to update the tap and the feed, how to roll back.
- **Seen.** Gifski has `maintaining.md`; Brew documents its own.
- **Sources.**  and the [gallery](../gallery/00-index.md)


### Community and sustainability

<a id="os-42"></a>

#### OS-42 · Issue and report response

**Medium** · Solo app **R** · Library **R** · CLI **R** · Large project **E**

- **Check.** the issue list; the sample in the audit script.
- **Why.** CHAOSS Time to First Response: how long before an activity gets a reply, excluding bots, optionally only maintainers. The Best Practices badge wants most bug reports acknowledged within the last 2 to 12 months and vulnerability reports answered in 14 days.
- **Fix.** State the expectation (SECURITY.md: 'within a week') and keep it. A short template reply that asks for the missing information also counts.
- **Seen.** Median first maintainer reply in the 2026-12-07 sample of recent closed issues: Stats 0.8 h (7 replies), Flask 1.8 h (10), Plash 5 h (10), Gifski 12 h (7), MonitorControl 48 h (10), Maccy 72 h (3), AltTab 1.2 h and Rectangle 232 h (one reply each). Samples are at most 12 issues and closed ones only.
- **Sources.** [S6](../resource-index.md#sources), [S7](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-43"></a>

#### OS-43 · Stale issue handling

**Low** · Solo app **O** · Library **R** · CLI **R** · Large project **R**

- **Check.** `actions/stale` workflow or `stale.yml`.
- **Why.** Old threads hide live ones. opensource.guide suggests closing unwanted contributions promptly and auto-closing unresponsive issues; it does not mention a general stale bot.
- **Fix.** Close with a reason when you decide. If you automate, use a long window (MonitorControl: 365 days then 7) and exempt labelled items.
- **Seen.** MonitorControl and Brew run one; 16 of 18 surveyed repos do not.
- **Sources.** [S4](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-44"></a>

#### OS-44 · Bus factor and continuity

**Medium** · Solo app **R** · Library **R** · CLI **R** · Large project **E**

- **Check.** `gh api repos/OWNER/REPO/contributors`; the audit script's absence factor.
- **Why.** CHAOSS Contributor Absence Factor: the smallest number of contributors holding 50% of the work. 1 means the project stops when one person does. opensource.guide asks organisations to give two people admin access.
- **Fix.** For a solo project: write down where the signing keys, tokens and domains are, keep an offline backup of the update-signing key, and state the maintenance status openly. Add a second admin when someone earns it.
- **Seen.** Top contributor share of the top ten: Stats 93%, ripgrep 93%, Ice 98%, AeroSpace 96%, curl 61%, Brew 44%, VS Code 16%.
- **Sources.** [S3](../resource-index.md#sources), [S4](../resource-index.md#sources), [S8](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-45"></a>

#### OS-45 · Privacy statement

**Medium** · Solo app **E** · Library **-** · CLI **R** · Large project **R**

- **Check.** README section, `docs/FAQ.md`, `PRIVACY.md`.
- **Why.** An app that runs privileged, reads sensors or phones home owes a plain statement: no telemetry, which hosts it contacts and why, what stays local. Stats lists its three hosts; Rectangle says it is local only apart from update checks.
- **Fix.** Three to six lines: collected data (none), network hosts and purpose, how to block them, where logs go. Keep it true in step with the code.
- **Seen.** The README of 4 of 10 macOS apps mentions privacy, telemetry or analytics (Stats, Rectangle, MonitorControl, Maccy; found by keyword, not read in full).
- **Delegate.** readme-expert (the text), security-expert (the claims)
- **Sources.**  and the [gallery](../gallery/00-index.md)

<a id="os-46"></a>

#### OS-46 · Localisation

**Low** · Solo app **O** · Library **O** · CLI **O** · Large project **R**

- **Check.** string catalogs, `*.lproj`, translation credits.
- **Why.** Translators widen the audience; the cost is keeping strings in step.
- **Fix.** Put strings in a catalog from the start; accept translations and credit them (Stats lists 37 languages).
- **Seen.** Stats lists 37 languages with translator credits.
- **Sources.**  and the [gallery](../gallery/00-index.md)

<a id="os-47"></a>

#### OS-47 · Accessibility

**Low** · Solo app **R** · Library **-** · CLI **O** · Large project **R**

- **Check.** VoiceOver labels in the UI code; `ACCESSIBILITY.md`.
- **Why.** Menu bar and settings UIs are used with VoiceOver and Voice Control. GitHub supports an ACCESSIBILITY.md community health file; cli/cli ships one.
- **Fix.** Label icon-only controls, test with VoiceOver once, note known gaps in the docs.
- **Seen.** cli/cli has `.github/ACCESSIBILITY.md`; none of the macOS apps does.
- **Sources.** [S11](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-48"></a>

#### OS-48 · Project status stated

**Medium** · Solo app **R** · Library **R** · CLI **R** · Large project **R**

- **Check.** README top, archived flag, last push date.
- **Why.** Users and Homebrew need to know whether the project lives. TODO Group has a guide on shutting a project down. Scorecard Maintained: smcFanControl scores 0 (last release 2018), Plash 1.
- **Fix.** Say 'maintained' by acting; say 'not maintained' in the README and archive the repo when it stops, naming a fork if there is one.
- **Seen.** smcFanControl: last release 2018-08-11, 47 open issues; Stats marks its fan control as not maintained.
- **Sources.** [S5](../resource-index.md#sources), [S9](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-49"></a>

#### OS-49 · Policy on AI-assisted reports and pull requests

**Low** · Solo app **O** · Library **R** · CLI **R** · Large project **R**

- **Check.** `CONTRIBUTING.md`, `AI_POLICY.md`.
- **Why.** Unvetted AI-written reports cost maintainers time: curl ended its paid bug bounty in January 2026 for that reason. ripgrep makes the policy a separate file and closes non-compliant contributions; Brew requires disclosure, human review and answering reviewers without AI.
- **Fix.** Three rules: disclose use, you reviewed it, you will answer review comments yourself. Say what you will close.
- **Seen.** ripgrep (`AI_POLICY.md`), Brew (CONTRIBUTING and a docs page).
- **Sources.** [S24](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

### Presentation

<a id="os-50"></a>

#### OS-50 · Project icon or logo

**Low** · Solo app **R** · Library **O** · CLI **O** · Large project **R**

- **Check.** An icon or logo file in the repo (`docs/img/`, `.github/`, the app's asset catalog); the README header; the social preview ([OS-16](#os-16)); the cask, store or package listing. Look at it next to the product it integrates with.
- **Why.** The icon is the project's face in the README header, the social card, the Dock and any listing. It must be original: Apple's review rules forbid another developer's icon, brand or product name in your icon or name without approval, and the same caution holds outside the App Store when a tool plugs into someone else's product.
- **Fix.** Draw a simple original mark that reads at 16 px and on light and dark backgrounds; keep the source file in the repo; reuse it for the README header, the social preview and the app or package listing. Name the host product in words ("for iTerm2"), never with its logo. If the icon has terms other than the code's license, say so ([RM-20](../../readme/playbook/12-checklist.md#rm-20)).
- **Seen.** The first README image is the app icon or logo in 7 of 10 surveyed macOS apps (Stats, Ice, MonitorControl, Maccy, Plash, Gifski, AeroSpace) and in bat, curl, Kubernetes and Flask; AltTab opens with a generated banner, smcFanControl with a screenshot, Rectangle with an uploaded asset not inspected (read 2026-12-09). filnik/iterm-claude-sidebar: `docs/img/icon.svg` in the README title and a `social-preview.png`, 2026-12-09. Third-party marks in icons: not surveyed.
- **Note.** An app bundle always has an icon, so for a shipped `.app` the question is only whether it is original; a script or plugin with a UI but no bundle rates as a solo app (R). A copied or lookalike brand mark is WEAK at any rating.
- **Delegate.** readme-expert (placement in the README, [RM-03](../../readme/playbook/12-checklist.md#rm-03))
- **Sources.** [S12](../resource-index.md#sources), [S33](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

<a id="os-51"></a>

#### OS-51 · Screenshots or a hero image of the UI

**Medium** · Solo app **E** · Library **-** · CLI **R** · Large project **R**

- **Check.** README images that show the product, not badges; `<picture>` with `prefers-color-scheme` sources; where the image comes from (a script or test that renders the real UI, or a hand-made mock); what the image shows (names, paths, hosts, customers, sessions).
- **Why.** Anything with a UI is judged by its picture before its text. A mock drifts from the product and stops being honest; a screenshot of the maintainer's own work leaks names, paths, customers or sessions to everyone who opens the repo, and stays in the git history after it is replaced. GitHub renders a light or dark image to match the viewer's theme with `<picture>` and `prefers-color-scheme`.
- **Fix.** Render the real UI with demo data only (fake sessions, placeholder hosts and names), from a script or test you can re-run at release time; ship light and dark variants with `<picture>`; commit the images to the repo. If a real screenshot was ever pushed, treat it as published.
- **Seen.** Light and dark variants (`<picture>`, `prefers-color-scheme` or `#gh-dark-mode-only`) in none of the 18 surveyed READMEs on 2026-12-09. AltTab's README banner is generated by `scripts/build_readme_svg.py`. filnik/iterm-claude-sidebar on 2026-12-09: `hero-light.png` and `hero-dark.png` through `<picture>`, showing demo projects (acme-web, billing-api); no script in the repository re-renders them. Private data in screenshots: not surveyed.
- **Note.** This audit asks only: does it exist, is it the real UI, are there light and dark variants, is the data fake. Size, alt text, placement and wording are readme-expert's ([RM-02](../../readme/playbook/12-checklist.md#rm-02) hero, [RM-14](../../readme/playbook/12-checklist.md#rm-14) images, [RM-32](../../readme/playbook/12-checklist.md#rm-32) CLI first command). A CLI without a TUI can use a terminal recording or a code block instead.
- **Delegate.** readme-expert ([RM-02](../../readme/playbook/12-checklist.md#rm-02), [RM-14](../../readme/playbook/12-checklist.md#rm-14)), security-expert (a real screenshot already in the history)
- **Sources.** [S32](../resource-index.md#sources) and the [gallery](../gallery/00-index.md)

### Release automation

<a id="os-52"></a>

#### OS-52 · Release skill (/build-release)

**Low** · Solo app **R** · Library **O** · CLI **R** · Large project **R**

- **Check.** `.claude/skills/build-release/SKILL.md`, or another `.claude/skills/*release*/SKILL.md`. It names the runbook's steps in order (preflight, version, notes, build and tag, package manager, publish) and checks what users get after publishing. Not applicable when the project has no releases.
- **Why.** Releases are rare, so steps get forgotten between them: a stale cask, a feed that still points to the old version, a checksum nobody compared. An agent that follows a written skill runs and verifies every step each time, and the maintainer keeps only the actions that cannot be undone. This complements [OS-41](#os-41): the runbook says what and why, the skill makes an agent do it and prove it.
- **Fix.** Write the skill from the OS-41 runbook. Stop the agent before commit, tag and push, and have it hand the maintainer the exact command. After publishing, have it check what users get: download the asset and compare its checksum with the notes, read the update feed or `releases/latest`, run the package manager's audit and livecheck in a temporary tap, and report. Put in the order the project needs: a cask that points at a tag must follow the tag, and one that an updater reads must precede the release.
- **Seen.** filnik/mac-fans, 2026-12-11: a notarized macOS app with Sparkle and a cask. Its skill runs preflight, version and build, notes, `release.sh`, one maintainer stop for commit and push, `gh release create`, then checks the Sparkle feed, the download's SHA-256 and Gatekeeper, `releases/latest` and the immutable flag, and updates the cask in the tap. filnik/iterm-claude-sidebar, same date: a script shipped as a tag tarball through a cask. Its skill has two maintainer stops (release commit and tag, tap commit) and the rule "the cask before the release", because the app's updater reads `releases/latest` and would record a failed upgrade if the tap still held the old version; it waits for the tap's CI before `gh release create`. Other surveyed repositories: not surveyed.
- **Note.** A skill is for agent-run releases; a project that releases from CI on a tag needs the workflow, not this. A library that publishes to a registry from CI is overkill here. The skill never replaces OS-41's page: keep both, and keep the steps in one place that the other points to.
- **Sources.** The two skills above and the [gallery](../gallery/00-index.md)
