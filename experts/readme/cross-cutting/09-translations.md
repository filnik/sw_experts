# How should a README handle other languages?

> **Category** · Cross-cutting | **Stack** · GitHub Markdown, translation platforms | **Lifetime** · Every README change

## Profile

Two different things are called translation: the app's own interface languages, and translated copies of the README. The studied projects treat them separately, and most of the maintenance pain comes from the second.

| Approach | How it works | Examples | Cost |
|---|---|---|---|
| List the app languages | A list of names with translator credits, no translated README | [Stats](../gallery/exelban-stats.md) (37 languages), [eul](../gallery/eul.md) | Low: the README stays one file |
| Link to the translation platform | A badge or a line pointing to Weblate or Crowdin | [Maccy](../gallery/maccy.md) (Weblate), [IINA](../gallery/iina.md) (Crowdin), [LocalSend](../gallery/localsend.md) (Weblate) | Low |
| Switcher line plus a few translated files | `English | 简体中文` at the top | [Rectangle](../gallery/rectangle.md) (`README.zh-Hans.md`), [Maccy](../gallery/maccy.md) (`README.zh-CN.md`) | Medium |
| Many translated READMEs in `docs/` | Flags or names, one file per language | [bat](../gallery/bat.md) (`doc/README-xx.md`), [RustDesk](../gallery/rustdesk.md) (`docs/README-XX.md`), [Starship](../gallery/starship.md) (`docs/<locale>/guide/README.md`), [Mos](../gallery/mos.md) (`README.<lang>.md`) | High: each file drifts |

## Patterns

**Bad ❌** Eight translated READMEs, each months behind the English one, with no way to tell.

**Good ✅** One source README, a short switcher, and a note on how fresh each translation is, or no translated README at all.

~~~markdown
English | [简体中文](README.zh-Hans.md)
~~~

## What great READMEs do

**Put the switcher at the top, one line.** [Rectangle](../gallery/rectangle.md) and [Maccy](../gallery/maccy.md) use a plain `English | 简体中文` line under the title; [LocalSend](../gallery/localsend.md) uses a bullet-separated row. Long flag rows ([Starship](../gallery/starship.md) with 15 flags, [RustDesk](../gallery/rustdesk.md) with a long bracketed list) push the pitch down; flags also stand for countries, not languages.

**Separate app translation from README translation.** The first is a product feature, the second is documentation. [Stats](../gallery/exelban-stats.md) lists UI languages with credits and invites more; its README is English only. [IINA](../gallery/iina.md) shows a localization badge from Crowdin, not translated README files. Credit translators by handle, as [Stats](../gallery/exelban-stats.md) does, because credit is the reward.

**Use a platform for app strings.** Weblate ([Maccy](../gallery/maccy.md), [LocalSend](../gallery/localsend.md)) and Crowdin ([IINA](../gallery/iina.md), [LinearMouse](../gallery/linearmouse.md)) give a badge that shows coverage and a place to contribute without editing files. [Rectangle](../gallery/rectangle.md) asks for pull requests against its strings file instead.

**Lower the barrier to fix a string.** [LinearMouse](../gallery/linearmouse.md) offers a paste-ready prompt a contributor can give a coding agent to find the string, fix it and open a pull request, as well as Crowdin. [Gifski](../gallery/gifski.md) answers the localization question in its FAQ.

**Keep a primary language that matches the audience.** [Mos](../gallery/mos.md) is written in Chinese first with six translated files and an English one; its images are per-locale (`assets/readme/zh-cn/`), so screenshots match the language of the text.

**Do not translate the parts that go stale first.** Release links, version numbers and requirements change every release. If a translated README exists, keep those parts as links to the English source or generate them.

## How to check

### Static

List `README.*.md` files and compare their last commit date with the main README's. Check that the switcher links resolve both ways (each translated file links back to the English one). Check that anchors referenced from issue forms exist in every language you claim to support.

### Dynamic

Open each translation on github.com and check install commands and download links against the latest release. A translation whose install step does not work is worse than none.

## How to apply

Default: English README only, plus a Supported languages list with credits and a Weblate or Crowdin link for the app. Add one translated README only when a language community asks for it and a named person maintains it; add a line at the top of that file stating which English version it follows. Do not add a country-flag row.

## Resources

- [Weblate](https://weblate.org) · [Crowdin](https://crowdin.com) · [Stats gallery entry](../gallery/exelban-stats.md)
- [what to move out](08-what-to-move-out.md) · [keeping it true](10-keeping-it-true.md)

## Playbook checks

[RM-21](../playbook/12-checklist.md#rm-21)
