# How does a project stay answerable and sustainable?

> **Category** · By area | **Stack** · Any public project | **Lifetime** · Always | **Checked** · 2026-12-07

## Profile

Checks [OS-11](../playbook/09-checklist.md#os-11), [OS-42](../playbook/09-checklist.md#os-42) to [OS-49](../playbook/09-checklist.md#os-49). The surveyed apps that users trust most (Stats, Maccy, Rectangle, Plash) differ widely in structure but share one thing: a maintainer who answers and says plainly what the project will and will not do. Response numbers below come from small samples of recent closed issues and show a tendency only.

## Rules

- **Response time is the product.** CHAOSS Time to First Response counts the time between an item needing attention and its first response, excluding bots. Measured medians (recent closed issues, maintainer replies only): Stats 0.8 h, Flask 1.8 h, Plash 5 h, Gifski 12 h, MonitorControl 48 h, Maccy 72 h. Say the expectation in SECURITY.md or CONTRIBUTING ("within a week") and keep it. The Best Practices badge wants most bug reports acknowledged and security reports answered within 14 days.
- **Stale handling is a decision, not a default.** opensource.guide recommends closing unwanted contributions promptly and mentions an auto-close for unresponsive issues, not a general stale bot. MonitorControl closes after 365 days of inactivity plus 7; Brew runs a stale workflow. For a solo app with a handful of open issues it is overkill.
- **Bus factor, in numbers.** CHAOSS Contributor Absence Factor is the smallest number of contributors holding 50% of the work. A solo app is 1. The remedy is not recruiting; it is custody: where the signing keys, tokens and domains are, an offline backup of the update-signing key, and a stated maintenance status. opensource.guide asks organisations to give at least two people admin access.
- **Status honesty.** Say "maintained" by acting. When it stops, say "not maintained" in the README and archive the repository; TODO Group has a guide on shutting a project down. smcFanControl shows the opposite: last release 2018, 47 open issues, Scorecard Maintained 0, and nothing in the repository says so.
- **Funding.** FUNDING.yml accepts github, patreon, ko_fi, open_collective, buy_me_a_coffee, liberapay, polar, thanks_dev, tidelift, community_bridge, issuehunt and up to four custom URLs; one username per external platform. List real channels, turn on the repository's Sponsorships feature, put one donate badge under the README's description and one donate line in its support section (no sponsor banners), and add `github:` once the Sponsors profile is approved ([S15](../resource-index.md#sources)).
- **Privacy statement for apps.** Say what is collected (nothing), which hosts the app contacts and why, how to block them. Stats lists three hosts; Rectangle's SECURITY.md says it is local-only apart from Sparkle checks. The text belongs to readme-expert; the claim must match the code, so check it with security-expert.
- **Localisation and accessibility.** Optional for a solo app unless users ask: Stats credits translators for 37 languages. Accessibility: label icon-only controls and test with VoiceOver once; GitHub supports an `ACCESSIBILITY.md` community health file and cli/cli ships one.
- **Policy on AI-assisted reports and PRs.** curl ended its paid bug bounty in January 2026 because of AI-generated reports. ripgrep makes its policy a file and closes non-compliant contributions; Brew requires disclosure, review by the author and human answers to review comments. For a solo app that does not take PRs, one line in CONTRIBUTING is enough.

## Patterns

**Bad ❌** A README that says "actively maintained" above a tracker with 47 unanswered issues.

**Good ✅**

~~~markdown
Fan Monitor has one maintainer, working on it in spare time: expect an answer within a week.
Only the latest release gets fixes. Unsolicited pull requests may be closed.
~~~

## Detection

`os-audit.py` section **Community**: absence factor, a sample of first-response and close times, least recently updated open item, stale automation. Read the open issues once by hand.

## Sources

[S3](../resource-index.md#sources) [S4](../resource-index.md#sources) [S7](../resource-index.md#sources) [S8](../resource-index.md#sources) [S9](../resource-index.md#sources) [S15](../resource-index.md#sources) [S24](../resource-index.md#sources); gallery: [Stats](../gallery/exelban-stats.md), [MonitorControl](../gallery/monitorcontrol.md), [smcFanControl](../gallery/smcfancontrol.md), [ripgrep](../gallery/ripgrep.md), [Homebrew/brew](../gallery/homebrew-brew.md).
