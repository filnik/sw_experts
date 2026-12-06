# What does a README need, and in what order?

> **Category** · Foundations | **Stack** · Any project on GitHub | **Lifetime** · First visit to every release

## Profile

A README has one job on the first visit: let a stranger decide in about ten seconds whether this is the thing they want, then get it running. Everything else is reference and belongs somewhere else. GitHub itself frames it that way: what the project does, why it is useful, how to get started, where to get help, who maintains it. [GitHub docs on READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)

| Layer | Question it answers | Typical size |
|---|---|---|
| Identity | What is this called, and what is it in one sentence? | Title, icon, one line |
| Proof | What does it look like when it works? | One hero image or GIF |
| Access | How do I get it, and will it run on my machine? | Install, requirements |
| Orientation | What does it do, and what do I do first? | 5 to 10 bullets, one first step |
| Support | What goes wrong, and where do I ask? | FAQ, issue link |
| Project | How is it licensed, funded, translated, contributed to? | A few lines each |

Strong app READMEs are short. [Stats](../gallery/exelban-stats.md) is 163 lines and [Ice](../gallery/ice.md) is 112; [KeepingYouAwake](../gallery/keepingyouawake.md) is 45 and [LinearMouse](../gallery/linearmouse.md) is 48. READMEs over 900 lines, such as [fzf](../gallery/fzf.md) and [bat](../gallery/bat.md), work because their audience is terminal users who want one page to search, and still push build and package matrices into other files elsewhere in the same repo. Do not copy that length for an app.

## Patterns

**Bad ❌** The README opens with a sponsor banner, nine badges and a table of contents, and the first sentence about the product arrives on screen two.

~~~markdown
[sponsor banner]
[badge] [badge] [badge] [badge] [badge] [badge] [badge] [badge] [badge]
## Table of Contents
## Background
## Philosophy
## Install
~~~

**Good ✅** Identity, proof and access fit in the first screen. The order follows the visitor's decisions.

~~~markdown
# Name
[icon]
[hero image]
One sentence: what it is, for whom.

## Installation
## Requirements
## Features
## FAQs
## License
~~~

## What great READMEs do

**They put the pitch in one sentence, the same sentence everywhere.** [Stats](../gallery/exelban-stats.md) uses its GitHub description as the first line; [Karabiner-Elements](../gallery/karabiner-elements.md) and [Zed](../gallery/zed.md) do the same with one sentence and no more. [Standard Readme](../gallery/standard-readme.md) makes this a rule: under 120 characters and equal to the package description.

**They reach install early.** In [Stats](../gallery/exelban-stats.md), [Hidden Bar](../gallery/hidden-bar.md), [LinearMouse](../gallery/linearmouse.md) and [KeepingYouAwake](../gallery/keepingyouawake.md) the download link or command appears within roughly the first 25 lines. Features come after.

**They state requirements next to install.** [Rectangle](../gallery/rectangle.md) puts System Requirements before Installation and links the last release for each older macOS range; [Hidden Bar](../gallery/hidden-bar.md) and [KeepingYouAwake](../gallery/keepingyouawake.md) do the same. See [macOS apps](../by-kind/05-macos-desktop-apps.md) for the full requirements pattern.

**They push depth out.** [Zed](../gallery/zed.md) links every long topic into docs/; [AltTab](../gallery/alt-tab.md) and [Hidden Bar](../gallery/hidden-bar.md) link manuals and architecture notes; [ripgrep](../gallery/ripgrep.md) points to a guide, an FAQ and a changelog. What to move and where: [what to move out](../cross-cutting/08-what-to-move-out.md).

**They answer the likely failures in the README.** [Stats](../gallery/exelban-stats.md), [Maccy](../gallery/maccy.md), [Gifski](../gallery/gifski.md) and [Rectangle](../gallery/rectangle.md) each have an FAQ or known-issues section titled with the user's symptom.

**They are honest about limits.** [ripgrep](../gallery/ripgrep.md) has a section on when not to use it; [Stats](../gallery/exelban-stats.md) marks fan control as not maintained; [MonitorControl](../gallery/monitorcontrol.md) lists hardware that will not work. Honesty reads as competence.

## Section order by reader decision

1. **Title and icon.** Name matches the repository, package and app name. Standard Readme requires this and a note explaining any mismatch. [spec](https://github.com/RichardLitt/standard-readme/blob/main/spec.md)
2. **Hero.** One image or GIF of the product in use. See [visuals](02-visuals.md).
3. **One-line description.**
4. **Status notice, only if needed.** Unmaintained, beta, impostor sites. [Maccy](../gallery/maccy.md) and [Pearcleaner](../gallery/pearcleaner.md) lead with a fake-site warning; [Hammerspoon](../gallery/hammerspoon.md) leads with a maintenance note. Keep it to one alert.
5. **Install.** Permalink download, package manager, one line per channel.
6. **Requirements.**
7. **Features.** Short, concrete.
8. **First steps or usage.** What to do right after install.
9. **FAQ and troubleshooting.**
10. **Privacy, support, contributing, translations, license.**
11. **Developer material.** Below a rule or in its own file. [Karabiner-Elements](../gallery/karabiner-elements.md) separates it with a horizontal rule; [LocalSend](../gallery/localsend.md) and [RustDesk](../gallery/rustdesk.md) do not, and their user path suffers.

A contents list helps only when the file is long. Standard Readme requires one above 100 lines; the shortest strong READMEs ([Stats](../gallery/exelban-stats.md), [Ice](../gallery/ice.md)) have none, and GitHub shows an automatic outline menu on any rendered Markdown file. [GitHub docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)

## How to check

### Static

Open the file and count: lines to the install command, lines to the first image, words in total, number of H2 headings. Read the first screen only, as a stranger. Run [RM-01 to RM-05](../playbook/12-checklist.md#rm-01) and [RM-22](../playbook/12-checklist.md#rm-22).

### Dynamic

Open the rendered page on github.com in a narrow window and in dark mode. Ask someone who has never seen the project to say what it is after ten seconds and to find the download link. Note where they hesitate.

## How to apply

Draft the first screen last, after the rest: it is a summary. Write the pitch, pick the single hero, then cut. For a menu bar app aim at 100 to 200 lines and fewer than 1,800 words. For a CLI or library, aim for the first command or code sample on the first screen and everything else behind links. Where makeareadme.com says too long is better than too short, the studied READMEs disagree: the good ones move depth into docs rather than trimming it. [makeareadme](https://www.makeareadme.com) · [gallery entry](../gallery/makeareadme.md)

## Resources

- [GitHub docs: About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) (location order `.github`, root, `docs`; content beyond 500 KiB is truncated) · [Standard Readme spec](https://github.com/RichardLitt/standard-readme/blob/main/spec.md) · [Awesome README](https://github.com/matiassingers/awesome-readme)
- [Gallery index](../gallery/00-index.md) · [visuals](02-visuals.md) · [tone and copy](04-tone-and-copy.md)

## Playbook checks

[RM-01](../playbook/12-checklist.md#rm-01) · [RM-05](../playbook/12-checklist.md#rm-05) · [RM-07](../playbook/12-checklist.md#rm-07) · [RM-22](../playbook/12-checklist.md#rm-22) · [RM-23](../playbook/12-checklist.md#rm-23)
