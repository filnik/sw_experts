# sharkdp/bat

> **Category** · Gallery | **Kind** · CLI (cat clone) | **Maintainers** · small team | **Checked** · 2026-12-07

**Source** · https://github.com/sharkdp/bat · GitHub REST and GraphQL API read on 2026-12-07 (`gh api`, read-only) · Scorecard https://api.securityscorecards.dev/projects/github.com/sharkdp/bat

## What it has

- All 22 external actions pinned to SHAs, permissions in all 3 workflows, Dependabot, SECURITY.md (3 lines, an email address).
- Four issue templates including `syntax_request` and `question`; FUNDING lists three maintainers.
- Release with many `.deb` and tarball assets per target; `CHANGELOG.md`; Discussions.

## Weak or missing

- No code of conduct or private reporting; no checksums or signatures on the assets; Scorecard 5.4, with Pinned-Dependencies 0 although every action is pinned and Token-Permissions 0 although every workflow has a permissions block (the cause was not investigated).

## Takeaway

A three-line security policy is accepted by Scorecard (Security-Policy 10).

## Facts

| Fact | Value |
|---|---|
| Stars, license, language | 61,870, Apache-2.0, Rust |
| Created, last push | 2018-04-21, 2026-12-06 |
| Description | A cat(1) clone with wings. |
| Topics, homepage | 8, none |
| Community profile health | 85% |
| CoC, security policy, Discussions | False, True, True |
| Own `.github` contents | .codecov.yml, FUNDING.yml, ISSUE_TEMPLATE, dependabot.yml, workflows |
| Issue templates | bug_report.md, config.yml, feature_request.md, question.md, syntax_request.md |
| Funding links (GraphQL) | GITHUB |
| Private vulnerability reporting | False |
| Default branch protected, rulesets | True, 0 |
| Workflows, with permissions block, external actions pinned | 3, 3, 22 of 22 |
| Dependabot, Renovate | True, False |
| Latest release | v0.27.0 on 2026-11-28, assets: bat-musl_0.27.0_musl-linux-amd64.deb, bat-musl_0.27.0_musl-linux-arm64.deb, bat-musl_0.27.0_musl-linux-armhf.deb, bat-musl_0.27.0_musl-linux-i686.deb ... |
| Median days between last 10 releases | 195 |
| Top contributor share of top ten | sharkdp 38% |
| Closed-issue sample | 4 issues, median 3.8 h to close, 0 with a maintainer reply, median n/a h |
| OpenSSF Scorecard | 5.4 on 2026-11-23 |

Notes: issue-response numbers come from the most recent closed issues only and a maintainer reply means an owner, member or collaborator comment. They show a tendency, not a service level.
