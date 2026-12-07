# cli/cli

> **Category** · Gallery | **Kind** · CLI (GitHub's official) | **Maintainers** · company team | **Checked** · 2026-12-07

**Source** · https://github.com/cli/cli · GitHub REST and GraphQL API read on 2026-12-07 (`gh api`, read-only) · Scorecard https://api.securityscorecards.dev/projects/github.com/cli/cli

## What it has

- Everything GitHub documents: `ACCESSIBILITY.md`, `CODE-OF-CONDUCT.md`, `CODEOWNERS`, `CONTRIBUTING.md`, `SECURITY.md`, `VULNERABILITY_REPORT.yml`, PR and issue templates, CodeQL, Dependabot.
- 249 of 251 external actions pinned; attestation, notarized macOS pkg, `checksums.txt`, immutable release.
- SECURITY.md says report to the HackerOne program first, private advisory second, and that a dependency CVE is only a vulnerability if reachable (govulncheck).
- An automated issue-triage workflow (`issue-triage.lock.yml`); the sample shows a median 0.1 h to close and no maintainer reply, which looks like automation and is not a human response time (not verified).

## Weak or missing

- Scorecard 7.4 with Token-Permissions 0 (4 of 19 workflows lack a block) and Fuzzing 0.

## Takeaway

The upper bound for a CLI: every file GitHub lists, plus automation for triage.

## Facts

| Fact | Value |
|---|---|
| Stars, license, language | 47,564, MIT, Go |
| Created, last push | 2019-10-03, 2026-12-07 |
| Description | GitHub’s official command line tool |
| Topics, homepage | 4, https://cli.github.com |
| Community profile health | 100% |
| CoC, security policy, Discussions | True, True, True |
| Own `.github` contents | ACCESSIBILITY.md, CODE-OF-CONDUCT.md, CODEOWNERS, CONTRIBUTING.md, ISSUE_TEMPLATE, PULL_REQUEST_TEMPLATE.md, SECURITY.md, VULNERABILITY_REPORT.yml, actions, agents, aw, codeql, dependabot.yml, extensions, golangci-lint-version, govulncheck-version, licenses.tmpl, mcp.json, scripts, skills, workflows |
| Issue templates | bug_report.md, config.yml, submit-a-design-proposal.md, submit-a-request.md |
| Funding links (GraphQL) | none |
| Private vulnerability reporting | True |
| Default branch protected, rulesets | True, 1 |
| Workflows, with permissions block, external actions pinned | 19, 15, 249 of 251 |
| Dependabot, Renovate | True, False |
| Latest release | v2.106.1 on 2026-12-04, assets: gh_2.106.1_checksums.txt, gh_2.106.1_linux_386.deb, gh_2.106.1_linux_386.rpm, gh_2.106.1_linux_386.tar.gz ... |
| Median days between last 10 releases | 5 |
| Top contributor share of top ten | mislav 27% |
| Closed-issue sample | 12 issues, median 0.1 h to close, 0 with a maintainer reply, median n/a h |
| OpenSSF Scorecard | 7.4 on 2026-11-30 |

Notes: issue-response numbers come from the most recent closed issues only and a maintainer reply means an owner, member or collaborator comment. They show a tendency, not a service level.
