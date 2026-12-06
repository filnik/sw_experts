# How does a README stay correct after the first release?

> **Category** · Cross-cutting | **Stack** · GitHub Actions, shields.io, release automation | **Lifetime** · Every release and every macOS update

## Profile

A README is true on the day it is written. It goes wrong in four ways: the UI changes and the screenshot lies, a requirement changes and the text lies, a link rots, or a number (version, downloads) is hard-coded. The studied READMEs show three defences: generate it, check it, or avoid putting it there.

| Rot | Defence | Seen in |
|---|---|---|
| Screenshot out of date | Host images outside the markdown so they can be replaced; or generate them | [Stats](../gallery/exelban-stats.md) (CDN), [AltTab](../gallery/alt-tab.md) (SVG built by a script) |
| Version or count out of date | Use a dynamic badge, or do not state it | [LinearMouse](../gallery/linearmouse.md) (release badge), [Zed](../gallery/zed.md) (endpoint badge); [Pearcleaner](../gallery/pearcleaner.md) hard-codes a version in its header |
| Requirement out of date | Change README and deployment target in one commit | [Stats](../gallery/exelban-stats.md) history: minimum macOS changes appear as README commits |
| Link rot | Link check in CI; prefer relative links | [ripgrep](../gallery/ripgrep.md), [bat](../gallery/bat.md) point to files in the repo |
| FAQ out of date | Add an entry when an issue repeats; delete when fixed | [Stats](../gallery/exelban-stats.md), [Rectangle](../gallery/rectangle.md) |
| Feature list out of date | Task-list roadmap with an owner | [Ice](../gallery/ice.md) (checked and unchecked) |
| Status out of date | A status notice at the top | [Pearcleaner](../gallery/pearcleaner.md) (on hold), [Hammerspoon](../gallery/hammerspoon.md) (unmaintained) |

## Patterns

**Bad ❌** Hard-coded numbers and a version in the header.

~~~markdown
**Version:** 5.4.3 · **Downloads:** 1.2 million · Supports macOS 13 to 26
~~~

**Good ✅** A badge that reads the release, a permalink that needs no number, a requirement stated once.

~~~markdown
[![Release](https://img.shields.io/github/v/release/owner/app)](https://github.com/owner/app/releases/latest)

Download [App.dmg](https://github.com/owner/app/releases/latest/download/App.dmg).
~~~

## What great READMEs do

**Generate what changes.** [AltTab](../gallery/alt-tab.md)'s README image is built by a script in the repository and, per the file's own header, release automation updates the stat markers (download and star counts). That moves the work from a person remembering to the release pipeline. A smaller version of the same idea: [Zed](../gallery/zed.md) keeps a JSON file in the repo for its badge, so the badge is a build artifact. [shields.io endpoint badges](https://shields.io/badges/endpoint-badge) read such a file.

**Use stable permalinks.** `releases/latest/download/<asset>` never needs a version ([Stats](../gallery/exelban-stats.md), [LinearMouse](../gallery/linearmouse.md)); it needs the asset name to stay fixed. Add a release-checklist line: asset name unchanged.

**Keep requirements and code in step.** Minimum macOS appears in the README, in the deployment target, in Homebrew cask metadata and on the website. [Stats](../gallery/exelban-stats.md)'s README log shows several commits for requirement changes alone (for example a correction of the minimum macOS). Treat the README line as part of the change that raised the deployment target.

**Let issues drive the FAQ.** [Stats](../gallery/exelban-stats.md) adds an entry when a question repeats and links the discussion; its bug form requires the reporter to confirm they read the FAQ, and the form config links `#faqs`. When a fix ships, delete the entry. Version-gated entries (macOS 26 menu bar privacy) should name the OS version so they can be retired.

**Own the anchors.** If an issue form or docs page links `README.md#faqs`, renaming the heading silently breaks it. Search for the anchor before renaming. See [GFM techniques](../foundations/03-gfm-techniques.md).

**State the status.** If you stop maintaining the project, say so at the top ([Pearcleaner](../gallery/pearcleaner.md), [Hammerspoon](../gallery/hammerspoon.md)). Delete the status note when work resumes.

## Link and image checks

- Run a Markdown link checker in CI on the README and docs, with an allowlist for rate-limited hosts. Two common tools are [lychee](https://github.com/lycheeverse/lychee) and [markdown-link-check](https://github.com/tcort/markdown-link-check); neither was studied here, so test them on your repository before trusting the result.
- Check every `img.shields.io` URL returns an image, and that every third-party badge service still exists.
- Check the download permalink with a HEAD request after each release: it should redirect to the asset and return 200.
- Keep image files in the repository or on infrastructure you control. Hot-linked images from a third-party host ([bat](../gallery/bat.md)'s imgur screenshots) can disappear.

## Screenshots that stay current

1. Decide the hero is a composition, then store the source (Figma, Keynote or a script) next to the images.
2. For UI that changes often, capture from a script: launch the app in a known state, capture the window, composite onto a background. A UI test target can capture screenshots as attachments, and a script can then compose them. This is a suggestion drawn from [AltTab](../gallery/alt-tab.md)'s approach of generating the README art, not a method any other studied README documents.
3. Add a release-checklist line: does the hero still match the UI? Check dark mode too.
4. Keep screenshots free of personal data (hostnames, IP addresses, file names). [Stats](../gallery/exelban-stats.md)'s popups show placeholder addresses.

## How to check

### Static

Search for hard-coded versions and numbers (`rg -n "[0-9]+\.[0-9]+\.[0-9]+" README.md`). Compare the README's minimum macOS with the deployment target in the project. List images and their hosts. List every anchor referenced from `.github/`.

### Dynamic

Run the link checker. HEAD the download permalink. Install from the README on a clean machine after each major macOS release.

## How to apply

Add a "README" line to the release checklist: permalink works, asset name unchanged, requirements match, hero matches UI, FAQ entries still apply. Add a CI job for links. Pick one generated element (a badge or the hero) and automate it.

## Resources

- [Shields.io](https://shields.io) · [lychee](https://github.com/lycheeverse/lychee) · [GitHub docs: relative links](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
- [visuals](../foundations/02-visuals.md) · [what to move out](08-what-to-move-out.md)

## Playbook checks

[RM-14](../playbook/12-checklist.md#rm-14) · [RM-26](../playbook/12-checklist.md#rm-26) · [RM-27](../playbook/12-checklist.md#rm-27) · [RM-30](../playbook/12-checklist.md#rm-30)
