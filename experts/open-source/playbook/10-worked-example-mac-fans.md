# Worked example: auditing filnik/mac-fans

> **Category** · Playbook | **Stack** · macOS menu bar app (Swift) with a root daemon (C) | **Checked** · 2026-12-07 13:27 UTC | **Mode** · read-only

## Profile

First run of the procedure on a real repository: [filnik/mac-fans](https://github.com/filnik/mac-fans), a solo-maintainer macOS menu bar app (Fan Monitor) with a root daemon, released as a Developer ID signed, notarized DMG with a Sparkle feed and a Homebrew tap. Type: **solo app**, absence factor 1 (the maintainer holds 100% of the top-ten commits, 31 in the sample), 0 stars, 5 releases, the newest on 2026-12-07. Command:

~~~sh
GH_CONFIG_DIR=~/.config/gh-personal python3 -I experts/open-source/playbook/os-audit.py ~/Documents/projects/mac-fans
~~~

Nothing in the target repository or its settings was changed. Branch protection was read at the time above; another process may have been editing it.

## Result

Of the 14 essential items for its type, 12 pass, OS-38 is weak and OS-15 is missing. The report below keeps the buckets of the [procedure](08-procedure.md).

### Essential missing

- **OS-15 · topics and website** · `topics: none`, `homepage: none`; the description is good. · Fix: `gh repo edit filnik/mac-fans --add-topic macos,menubar,fan-control,apple-silicon,smc,swift --homepage https://github.com/filnik/mac-fans/blob/main/docs/README.md` (or the product page when one exists). Ask first.

### Recommended missing

1. **OS-44 · continuity** · The Sparkle EdDSA key lives "in the login keychain only" (docs/RELEASE.md line 18) and no backup is described. Every installed copy trusts that key and the permanent feed URL. · Fix: keep an offline encrypted backup and say in RELEASE.md where the key, notary profile and the `updates.neednerd.dev` domain are held and who could take over.
2. **OS-16 · social preview** · `usesCustomOpenGraphImage: false`, so a shared link shows GitHub's generic card. · Fix: upload a 1280x640 px image (icon, name, one line) in Settings, Social preview. UI only; no API.
3. **OS-37 · immutable releases** · latest release `immutable: false`. The documented flow publishes the DMG and `appcast.xml` together with `gh release create`, which fits. · Fix: enable in the repository settings; do not patch assets after publishing.
4. **OS-31 · checksum** · assets are `Fan-Monitor-0.1.4.dmg` and `appcast.xml` only. The cask carries the sha256 and Sparkle verifies an EdDSA signature, so the exposure is small. · Fix: add the DMG's SHA-256 to the release notes (`shasum -a 256`), a line in the release script.
5. **OS-28 · pinned actions** · 0 of 4 external actions pinned (`actions/checkout@v4`, `github/codeql-action/*@v3`). Low value here: CI holds no secrets and does not build the release, and Dependabot already updates the actions monthly. · Fix: pin to SHAs with a version comment; Dependabot keeps them current.

### Present but weak

- **OS-03 · CONTRIBUTING** · 96 lines of layout and rules, no statement on outside pull requests or that there is one maintainer (SECURITY.md says it). · Fix: two lines at the top, as Stats does in its README.
- **OS-08 · issue forms** · one form (`bug_report.yml`); no feature or question form. `blank_issues_enabled: true` is deliberate (the app's Report a Problem opens `/issues/new`) and documented in `config.yml`. · Fix: optional feature form; keep blank issues on.
- **OS-38 · versioning** · tags `v0.1.4`, changelog headings `0.1.4 (build 5)`, but no sentence says whether this is SemVer or what may break before 1.0. · Fix: one line in CHANGELOG.md.
- **OS-39 · tap** · `filnik/homebrew-tap` has the cask with `livecheck` (Sparkle), `auto_updates true`, `zap` and a caveat, but no `.github` folder, so no CI audits the cask on a change. · Fix: optional workflow running `brew audit --cask --strict` on tap pull requests.

### Present and fine

OS-01 MIT license · OS-02 README, `docs/` and `docs/FAQ.md` exist (quality is readme-expert's) · OS-05 SECURITY.md covers supported versions, a one-week response, a private channel, scope and out-of-scope · OS-06 notes on every release (0 of 5 empty) and a CHANGELOG (OS-07) · OS-11 FUNDING.yml with a PayPal link, Sponsorships enabled; add `github: filnik` when the Sponsors profile is approved · OS-14 contact links in `config.yml` · OS-19 private vulnerability reporting on · OS-20 Dependabot alerts and security updates on, 0 open alerts · OS-21 `dependabot.yml` for `swift` (/app) and `github-actions` · OS-22 secret scanning and push protection enabled · OS-23 CodeQL for C/C++ and Swift, last analysis 2026-12-07 · OS-24 `main` requires the `check.sh --all` check and blocks force pushes; no reviews required (right for one person) · OS-26 CI on push and pull request on `macos-26` · OS-27 top-level `contents: read`, repository default token read · OS-36 Developer ID, hardened runtime, notarytool and stapling, documented in RELEASE.md (not re-verified with `spctl` on a downloaded DMG) · OS-40 Sparkle with an EdDSA-signed feed that redirects to Releases · OS-41 RELEASE.md · OS-45 privacy section in README and FAQ (no analytics; update checks only) · OS-47 accessibility modifiers in 18 Swift files · OS-25 community profile 71% (a floor).

### Overkill for this project (skip)

OS-04 code of conduct (no Discussions, one maintainer) · OS-09 PR template · OS-10 CODEOWNERS · OS-12 CITATION.cff · OS-13 governance file · OS-17 Discussions · OS-29 Scorecard (no result yet: too few stars) · OS-30 Best Practices badge · OS-33 detached signatures (notarization is the signature) · OS-34 SBOM · OS-35 reproducible builds · OS-43 stale bot (one open item) · OS-46 localisation (already in four languages, optional) · OS-49 AI policy (optional one line if PRs are taken).

### Not reachable by design

OS-32 build attestations need a CI-built release; the signing key, Developer ID and notary credentials stay on the maintainer's Mac (workflow comment and RELEASE.md). The equivalent trust here is notarization plus the EdDSA-signed feed.

### OPEN

- OS-42 response time: no closed issues yet, so no sample.
- OS-02 README, docs and FAQ quality: run `/readme-expert`.
- OS-36 clean-machine check: install the published DMG on a fresh user and run `spctl --assess --type execute`.
- OS-20 and OS-22 were readable because the token has admin on this repository; for another owner they print "not visible".

## What the example showed about the panel

- The script reported a Swift project but found no `Info.plist` and no appcast file in the repository: the feed lives on `updates.neednerd.dev`, outside the repo. The type hint therefore needed the README to confirm it.
- GitHub's GraphQL `issueTemplates` returned an empty list and the REST `issue_template` field was false although `bug_report.yml` exists: listing the folder is the only reliable check, as in the survey.

## Sources

[Checklist](09-checklist.md), [gallery](../gallery/00-index.md), repository files read 2026-12-07: `.github/workflows/ci.yml`, `.github/workflows/codeql.yml`, `.github/dependabot.yml`, `.github/ISSUE_TEMPLATE/config.yml`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `docs/RELEASE.md`, and `filnik/homebrew-tap` `Casks/fan-monitor.rb`.
