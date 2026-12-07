# Homebrew/brew

> **Category** · Gallery | **Kind** · CLI and package manager | **Maintainers** · large org | **Checked** · 2026-12-07

**Source** · https://github.com/Homebrew/brew · GitHub REST and GraphQL API read on 2026-12-07 (`gh api`, read-only) · Scorecard https://api.securityscorecards.dev/projects/github.com/Homebrew/brew

## What it has

- 23 workflows all with permissions, 117 of 118 external actions pinned, Dependabot, CodeQL, SBOM workflow, stale workflow, attestations, notarization step, a `denied-licenses.txt` file.
- Nine rulesets including merge queue and CODEOWNERS approval; immutable releases; private reporting on.
- CONTRIBUTING has an AI/LLM rule set: disclose, review, attribute to a human, answer reviewers yourself, one AI PR at a time for non-maintainers.

## Weak or missing

- Scorecard 6.9 with Token-Permissions 0 and CII 0 despite the permissions blocks (job-level write scopes).
- The API reports zero open issues (cause not checked).

## Takeaway

A package manager is also the policy-setter for casks: it requires Gatekeeper to pass.

## Facts

| Fact | Value |
|---|---|
| Stars, license, language | 50,532, BSD-2-Clause, Ruby |
| Created, last push | 2016-03-06, 2026-12-07 |
| Description | 🍺 The Package Manager for Everywhere |
| Topics, homepage | 5, https://brew.sh |
| Community profile health | 100% |
| CoC, security policy, Discussions | True, True, False |
| Own `.github` contents | ISSUE_TEMPLATE, PULL_REQUEST_TEMPLATE.md, actionlint-matcher.json, actionlint.yaml, codecov.yml, codeql, denied-licenses.txt, dependabot.yml, release.yml, scripts, workflows |
| Issue templates | bug.yml, config.yml, feature.yml |
| Funding links (GraphQL) | GITHUB, OPEN_COLLECTIVE, PATREON |
| Private vulnerability reporting | True |
| Default branch protected, rulesets | True, 9 |
| Workflows, with permissions block, external actions pinned | 23, 23, 117 of 118 |
| Dependabot, Renovate | True, False |
| Latest release | 7.0.19 on 2026-12-02, assets: Homebrew.pkg |
| Median days between last 10 releases | 4 |
| Top contributor share of top ten | MikeMcQuaid 44% |
| Closed-issue sample | 1 issues, median 5.1 h to close, 0 with a maintainer reply, median n/a h |
| OpenSSF Scorecard | 6.9 on 2026-11-30 |

Notes: issue-response numbers come from the most recent closed issues only and a maintainer reply means an owner, member or collaborator comment. They show a tendency, not a service level.
