# kubernetes/kubernetes

> **Category** · Gallery | **Kind** · infrastructure platform | **Maintainers** · foundation | **Checked** · 2026-12-07

**Source** · https://github.com/kubernetes/kubernetes · GitHub REST and GraphQL API read on 2026-12-07 (`gh api`, read-only) · Scorecard https://api.securityscorecards.dev/projects/github.com/kubernetes/kubernetes

## What it has

- No workflows in `.github/workflows`; the top contributor in the API is a bot, `k8s-ci-robot`, so CI and merging run outside GitHub Actions.
- `OWNERS` files, `SUPPORT.md`, SECURITY.md with supported versions, four issue forms (bug, enhancement, failing test, flaking test), PR template, a `CHANGELOG` directory and file.
- Scorecard 7.6 (Code-Review 10, Fuzzing 10, CII-Best-Practices 5).

## Weak or missing

- 1,917 open issues and 1,471 open PRs; CONTRIBUTING is 9 lines; private reporting is off.

## Takeaway

At this size the repo files are signposts to a separate contributor site and bot-driven process.

## Facts

| Fact | Value |
|---|---|
| Stars, license, language | 128,965, Apache-2.0, Go |
| Created, last push | 2014-06-06, 2026-12-06 |
| Description | Production-Grade Container Scheduling and Management |
| Topics, homepage | 4, https://kubernetes.io |
| Community profile health | 100% |
| CoC, security policy, Discussions | True, True, False |
| Own `.github` contents | ISSUE_TEMPLATE, OWNERS, PULL_REQUEST_TEMPLATE.md, SECURITY.md |
| Issue templates | bug-report.yaml, config.yml, enhancement.yaml, failing-test.yaml, flaking-test.yaml |
| Funding links (GraphQL) | none |
| Private vulnerability reporting | False |
| Default branch protected, rulesets | True, 0 |
| Workflows, with permissions block, external actions pinned | 0, 0, 0 of 0 |
| Dependabot, Renovate | False, False |
| Latest release | v1.38.0-rc.0 on 2026-12-04, assets: none |
| Median days between last 10 releases | 0 |
| Top contributor share of top ten | k8s-ci-robot 63% |
| Closed-issue sample | 1 issues, median 1.7 h to close, 1 with a maintainer reply, median 1.7 h |
| OpenSSF Scorecard | 7.6 on 2026-11-16 |

Notes: issue-response numbers come from the most recent closed issues only and a maintainer reply means an owner, member or collaborator comment. They show a tendency, not a service level.
