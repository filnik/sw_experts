# exelban/stats

> **Category** · Gallery | **Kind** · macOS menu bar app (system monitor with a fan module) | **Maintainers** · solo | **Checked** · 2026-12-07

**Source** · https://github.com/exelban/stats · GitHub REST and GraphQL API read on 2026-12-07 (`gh api`, read-only) · Scorecard https://api.securityscorecards.dev/projects/github.com/exelban/stats · cask https://formulae.brew.sh/api/cask/stats.json

## What it has

- Policy in the README, not in files: no CONTRIBUTING, no code of conduct, no SECURITY.md; the README section says open source but not open contribution and that unsolicited PRs may be closed.
- FUNDING.yml lists GitHub, Patreon, Ko-fi and PayPal; the README carries no sponsor block.
- Issue forms plus `config.yml`; one of its six workflows is named `issue-template.yaml`.
- One release asset with a fixed name (`Stats.dmg`), notes grouped under Bug fixes with issue numbers, a release about every 6 days (median of the last 10).
- Notarization step in `release.yaml`; private vulnerability reporting is on.

## Weak or missing

- Default branch not protected; no Dependabot; none of 11 external actions pinned; `permissions:` in 2 of 6 workflows.
- Scorecard 3.3 (Code-Review 0, Token-Permissions 0, Signed-Releases 0, Security-Policy 0) while the maintainer replies to issues in a median 0.8 h (7 replies in the sample).
- Private reporting is on but there is no SECURITY.md to point at it.

## Takeaway

Popularity and a low structural score coexist. What carries the project is response time, a fixed asset name and a FAQ that grows from issues.

## Facts

| Fact | Value |
|---|---|
| Stars, license, language | 43,890, MIT, Swift |
| Created, last push | 2019-05-29, 2026-12-06 |
| Description | macOS system monitor in your menu bar |
| Topics, homepage | 14, https://mac-stats.com |
| Community profile health | 42% |
| CoC, security policy, Discussions | False, False, False |
| Own `.github` contents | FUNDING.yml, ISSUE_TEMPLATE, workflows |
| Issue templates | bug_report.yml, config.yml, feature_request.yml |
| Funding links (GraphQL) | CUSTOM, GITHUB, KO_FI, PATREON |
| Private vulnerability reporting | True |
| Default branch protected, rulesets | False, 0 |
| Workflows, with permissions block, external actions pinned | 6, 2, 0 of 11 |
| Dependabot, Renovate | False, False |
| Latest release | v3.1.3 on 2026-12-06, assets: Stats.dmg |
| Median days between last 10 releases | 6 |
| Top contributor share of top ten | exelban 93% |
| Closed-issue sample | 12 issues, median 6.9 h to close, 7 with a maintainer reply, median 0.8 h |
| OpenSSF Scorecard | 3.3 on 2026-11-30 |

Notes: issue-response numbers come from the most recent closed issues only and a maintainer reply means an owner, member or collaborator comment. They show a tendency, not a service level.
