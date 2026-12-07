# BurntSushi/ripgrep

> **Category** · Gallery | **Kind** · CLI (search) | **Maintainers** · solo | **Checked** · 2026-12-07

**Source** · https://github.com/BurntSushi/ripgrep · GitHub REST and GraphQL API read on 2026-12-07 (`gh api`, read-only) · Scorecard https://api.securityscorecards.dev/projects/github.com/BurntSushi/ripgrep

## What it has

- `AI_POLICY.md` linked from an 8-line CONTRIBUTING: contributions that break it are closed.
- 34 assets on the latest release, a `.sha256` for each, and a build-provenance attestation step pinned to a SHA.
- Permissions blocks in all 3 workflows; `CHANGELOG.md`; Discussions; Scorecard Fuzzing 10.

## Weak or missing

- No SECURITY.md or private reporting; no Dependabot; only 1 of 21 external actions pinned.
- Scorecard Signed-Releases 0 even though attestations are published: the check looks for signature files.
- One long gap between releases (median 38 days).

## Takeaway

Shows that attestations and Scorecard disagree, and that an AI policy can be a single file.

## Facts

| Fact | Value |
|---|---|
| Stars, license, language | 70,890, Unlicense, Rust |
| Created, last push | 2016-03-11, 2026-11-24 |
| Description | ripgrep recursively searches directories for a regex pattern while respecting your gitignore |
| Topics, homepage | 10, none |
| Community profile health | 71% |
| CoC, security policy, Discussions | False, False, True |
| Own `.github` contents | FUNDING.yml, ISSUE_TEMPLATE, workflows |
| Issue templates | bug_report.yml, config.yml, feature_request.md |
| Funding links (GraphQL) | GITHUB |
| Private vulnerability reporting | False |
| Default branch protected, rulesets | True, 0 |
| Workflows, with permissions block, external actions pinned | 3, 3, 1 of 21 |
| Dependabot, Renovate | False, False |
| Latest release | 16.0.0 on 2026-11-22, assets: ripgrep-16.0.0-aarch64-apple-darwin.tar.gz, ripgrep-16.0.0-aarch64-apple-darwin.tar.gz.sha256, ripgrep-16.0.0-aarch64-pc-windows-msvc.zip, ripgrep-16.0.0-aarch64-pc-windows-msvc.zip.sha256 ... |
| Median days between last 10 releases | 38 |
| Top contributor share of top ten | BurntSushi 93% |
| Closed-issue sample | 5 issues, median 44.1 h to close, 1 with a maintainer reply, median 6.2 h |
| OpenSSF Scorecard | 5.4 on 2026-11-23 |

Notes: issue-response numbers come from the most recent closed issues only and a maintainer reply means an owner, member or collaborator comment. They show a tendency, not a service level.
