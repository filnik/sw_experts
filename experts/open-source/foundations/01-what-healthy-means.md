# What does a healthy open source project look like, and who measures it?

> **Category** · Foundations | **Stack** · GitHub projects | **Lifetime** · Launch to retirement | **Checked** · 2026-12-07

## Profile

No single standard defines a healthy project. Six public sources each measure a slice, and each has a blind spot. The panel uses all of them as inputs and rates every item by project type, because a 44,000-star solo app (Stats) scores 3.3 on Scorecard and 42% on GitHub's community profile while answering issues in under an hour. The list of items is in the [checklist](../playbook/09-checklist.md); the sources are in the [resource index](../resource-index.md#sources).

| Source | What it measures | Blind spot |
|---|---|---|
| [GitHub community profile](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/about-community-profiles-for-public-repositories) | Presence of README, license, contributing, code of conduct, issue templates, security policy, as a percentage | Counts files, not behaviour; in this survey its `issue_template` field was false for every repo, including ones with working forms |
| [opensource.guide](https://opensource.guide/starting-a-project/) | What to ship at launch (license, README, contributing, code of conduct), how to govern, how to avoid burnout | Written for projects that want a community; silent on release signing and supply chain |
| [OpenSSF Scorecard](https://github.com/ossf/scorecard/blob/main/docs/checks.md) | 20 automated checks, each with a risk level (Critical to Low) | Measures structure: Stats 3.3, Rectangle 5.9, curl 7.9. Does not read attestations (ripgrep publishes them and scores Signed-Releases 0) |
| [OpenSSF Best Practices badge](https://www.bestpractices.dev/en/criteria/0) | 67 passing-level criteria in six groups, self-certified | Needs a project website, and some criteria (crypto, key lengths) do not apply to an app |
| [CHAOSS metrics](https://chaoss.community/kb/metric-time-to-first-response/) | Time to First Response; Contributor Absence Factor | Definitions only; no thresholds, so the panel reports the numbers it measures |
| [TODO Group guides](https://todogroup.org/guides/) | Starting, running and shutting down projects, mostly from the company side | OSPO-oriented; the useful pieces for one person are the start and shutdown guides |

## Rules

- **Treat each source as a lens, never as the goal.** Raising the Scorecard number or the community percentage by adding files that nobody needs is the failure mode this panel exists to prevent.
- **Rate by project type.** The same file is essential for a library with downstream users and overkill for a menu bar app with one maintainer. See [proportion](02-proportion-by-project-type.md).
- **Prefer outcomes to artefacts.** A reply within a day (CHAOSS Time to First Response) and a signed, notarized release matter more to a user than a `CODEOWNERS` file. The survey shows the pattern: the macOS apps with the largest followings reply in hours and ship one fixed-name asset, while their structural scores stay under 6.
- **Delegate depth.** The README, `docs/` and the FAQ belong to readme-expert. Threat modelling, helper hardening and the history leak scan belong to security-expert. This panel records that the artefacts exist and sends the rest.
- **Record dates.** Every number in the gallery was read on 2026-12-07 and will drift; a Scorecard result can be years old (VS Code's public result dates from 2022-08-15).

## Patterns

**Bad ❌** "The community profile says 71%, so add a code of conduct, a PR template and CODEOWNERS."

**Good ✅** "A solo macOS app with a root daemon. Essential today: notarized release, SECURITY.md with private reporting on, CI on pull requests, tokens at least privilege. The 71% profile lacks a code of conduct and a PR template: both are overkill here."

## Detection

Read the [gallery](../gallery/00-index.md) before recommending anything: each recommendation should be traceable either to a standard in the table or to a surveyed repo that does it, and the report should say which.

## Sources

The rows above link their pages. Dates and fetch notes are in the [resource index](../resource-index.md#sources).
