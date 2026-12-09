# Which repository settings and security features should be on?

> **Category** · By area | **Stack** · GitHub projects | **Lifetime** · Launch, then at each audit | **Checked** · 2026-12-09

## Profile

Settings are the part of a project that no file shows, so a clone cannot reveal them and an audit must read them with `gh api` (read-only). Checks [OS-15](../playbook/09-checklist.md#os-15) to [OS-25](../playbook/09-checklist.md#os-25), and the presentation items [OS-50](../playbook/09-checklist.md#os-50) and [OS-51](../playbook/09-checklist.md#os-51). GitHub's own guide lists the features to turn on for a public repository: security policy, dependency graph, Dependabot alerts, security updates and version updates, dependency review, code scanning, secret scanning and push protection. Code scanning, secret scanning with push protection, alerts, security updates and dependency review are stated as available to all public repositories. [GitHub Docs, Securing your repository](https://docs.github.com/en/code-security/getting-started/securing-your-repository), fetched 2026-12-07.

## Rules

- **Turn on the free ones first.** For every type: private vulnerability reporting, Dependabot alerts and security updates, secret scanning and push protection. Each is one API call or one toggle and each is essential ([OS-19](../playbook/09-checklist.md#os-19), [OS-20](../playbook/09-checklist.md#os-20), [OS-22](../playbook/09-checklist.md#os-22)).
- **A SECURITY.md that links to a disabled form is a broken promise.** Check both together. Large projects may legitimately route elsewhere (cli/cli to HackerOne first and a private advisory second; curl ended its paid bounty in January 2026), so rate private reporting recommended, not essential, for them.
- **Protect the default branch in proportion.** For one maintainer: require the CI check, block force pushes and deletion. Scorecard's tiers put those first and note that requiring a review is often infeasible with one participant. Rulesets work on a personal-account repository (AeroSpace) and several can apply at once; classic branch protection and rulesets are enforced together. [GitHub Docs, About rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets).
- **Metadata is discovery.** Description equal to the README tagline, five to ten topics with the words people search for, a homepage. A social preview image is 1280x640 px for best display, PNG, JPG or GIF, under 1 MB, and can only be set in the UI. [GitHub Docs, social preview](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview).
- **Icon and screenshots are the face.** One original icon serves the README header, the social preview and any listing; never another product's logo, even when the tool plugs into it ([Apple App Store Review Guidelines 4.1(c)](https://developer.apple.com/app-store/review/guidelines/)). Screenshots come from the real UI with demo data only, in light and dark through `<picture>` ([GitHub Changelog, 2022-08-15](https://github.blog/changelog/2022-08-15-specify-theme-context-for-images-in-markdown-ga)); a screenshot of real work is published for good once pushed.
- **Discussions and labels are inboxes and promises.** Enable Discussions only if you will read them; apply `good first issue` and `help wanted` only if you want contributors. GitHub's docs name those two labels for newcomers.
- **Dependabot file name.** The version-updates file is `.github/dependabot.yml`. MonitorControl has `.github/.dependabot.yml`; whether GitHub reads that name was not tested, so report it as unconfirmed.
- **Write access.** Most security settings need admin to read or change. When the token lacks it, the audit prints "not visible" and the item becomes OPEN, not FAIL.

## Patterns

**Bad ❌** Reading `security_and_analysis` as null and concluding scanning is off.

**Good ✅** "Not visible with this token; ask the owner to confirm in Settings, Code security." Then list it as OPEN.

~~~sh
gh api repos/OWNER/REPO/private-vulnerability-reporting --jq .enabled
gh api repos/OWNER/REPO --jq .security_and_analysis
gh api repos/OWNER/REPO/rules/branches/main
~~~

## Detection

`os-audit.py` section **Repository settings**. The write commands in the checklist (`gh repo edit`, `gh api -X PUT`, `-X PATCH`) are shown as fixes only; run them when the owner says so.

## Sources

[S5](../resource-index.md#sources) [S10](../resource-index.md#sources) [S12](../resource-index.md#sources) [S16](../resource-index.md#sources) [S23](../resource-index.md#sources) [S32](../resource-index.md#sources) [S33](../resource-index.md#sources); gallery: [AeroSpace](../gallery/aerospace.md), [cli/cli](../gallery/github-cli.md), [curl](../gallery/curl.md), [MonitorControl](../gallery/monitorcontrol.md).
