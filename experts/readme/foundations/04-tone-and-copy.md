# How should the README sound?

> **Category** · Foundations | **Stack** · English prose, any project | **Lifetime** · Until the product changes

## Profile

Good README copy is plain, specific and short. It says what the thing does in the user's vocabulary, gives the next action as an imperative, and states limits without apology. The best examples have almost no adjectives.

| Element | What works | Example |
|---|---|---|
| Tagline | Category plus place plus one differentiator, under about 80 characters | [Stats](../gallery/exelban-stats.md): macOS system monitor in your menu bar. [LinearMouse](../gallery/linearmouse.md): the mouse and trackpad utility for Mac |
| Feature bullet | Noun-first, concrete, one line | [Stats](../gallery/exelban-stats.md): CPU utilization, Memory usage, Battery level |
| Install step | Imperative, one action | [Stats](../gallery/exelban-stats.md): open the DMG and move the app to Applications |
| FAQ title | The symptom in the user's words | [Maccy](../gallery/maccy.md): why it does not paste |
| Limit | A flat statement | [KeepingYouAwake](../gallery/keepingyouawake.md): No, with the reason in one line |

## Patterns

**Bad ❌** Hype, adjectives and a claim that cannot be checked.

~~~markdown
SuperMon is a blazing-fast, next-generation, revolutionary system monitor that
will supercharge your workflow with powerful, beautiful, intuitive insights!
~~~

**Good ✅** The category, the place, the proof.

~~~markdown
SuperMon is a system monitor for your macOS menu bar. It shows CPU, memory,
disk and network use, and sensor temperatures.
~~~

## What great READMEs do

**One-line taglines of the form "what, where".** [Stats](../gallery/exelban-stats.md), [LinearMouse](../gallery/linearmouse.md), [Rectangle](../gallery/rectangle.md) (a window management app for macOS, based on Spectacle) and [AeroSpace](../gallery/aerospace.md) (an i3-like tiling window manager for macOS) each name the category and the platform. An analogy to a known tool ([AeroSpace](../gallery/aerospace.md) to i3, [Rectangle](../gallery/rectangle.md) to Spectacle, [Zed](../gallery/zed.md) to its authors' earlier projects) does the work of a paragraph.

**Bullets state capabilities, not qualities.** "Fast, lightweight, beautiful" says nothing; "Based on mpv", "picture-in-picture", "Touch Bar support" can be verified ([IINA](../gallery/iina.md)). Maccy's five bullets are the exception that works because the product is small ([Maccy](../gallery/maccy.md)). Lead each bullet with a bold term when there are more than six ([Mos](../gallery/mos.md), [fzf](../gallery/fzf.md): Portable, Fast, Programmable, Batteries-included). Keep each to one line; [MonitorControl](../gallery/monitorcontrol.md)'s multi-clause bullets are the cautionary case.

**They explain how it works in two lines when it does something invasive.** [KeepingYouAwake](../gallery/keepingyouawake.md) says it wraps the system caffeinate tool. [Stats](../gallery/exelban-stats.md) lists the three hosts it contacts. [LocalSend](../gallery/localsend.md) states the protocol and where certificates come from. Trust comes from specifics.

**They set expectations after install.** [Hammerspoon](../gallery/hammerspoon.md) says it does nothing out of the box until the user writes a config; [Rectangle](../gallery/rectangle.md) says the shortcuts are self-explanatory and explains only the snap areas.

**They say no.** [ripgrep](../gallery/ripgrep.md) lists reasons not to use it; [Stats](../gallery/exelban-stats.md) says fan control is not maintained and unsolicited pull requests are not accepted; [Mos](../gallery/mos.md) lists what it will not merge; [AeroSpace](../gallery/aerospace.md) says issues go to discussions first. A clear no saves the maintainer a week of replies.

**They allow a little voice.** [NetNewsWire](../gallery/netnewswire.md) says, about support, do not send money; [Maccy](../gallery/maccy.md) has a Motivation section; [ripgrep](../gallery/ripgrep.md) tells the reader that one benchmark is never enough. One light line per README is enough. [AeroSpace](../gallery/aerospace.md) shows the other side: its long notarization note turns into an argument.

## Style rules

- **Second person, present tense, imperative.** "Open the app and drag the icon", not "The user should open".
- **Name things the way the UI does.** Quote the exact menu path: "System Settings → Privacy & Security → Location Services" ([Stats](../gallery/exelban-stats.md)). Bold labels the reader will click.
- **Numbers and conditions over adjectives.** "Disabling Sensors and Bluetooth can cut CPU use by up to 50% in some cases" ([Stats](../gallery/exelban-stats.md)) beats "very efficient".
- **No emoji in headings.** [Hidden Bar](../gallery/hidden-bar.md) and [Starship](../gallery/starship.md) use them and the anchors get awkward; [Excalidraw](../gallery/excalidraw.md) uses one per feature bullet, which can work if consistent.
- **No hype words:** blazing, revolutionary, next-generation, seamless, powerful, beautiful, effortless. Delete them and see if the sentence still holds.
- **Write for two readers:** the visitor deciding, and the user stuck. Do not mix them: decision content on top, rescue content (FAQ) below.
- **Do not narrate your history** above the install, unless it is a status notice. [Pearcleaner](../gallery/pearcleaner.md)'s on-hold statement is honest but sits above the product.
- **One idea per sentence, short paragraphs.** Nothing in a README needs a paragraph over four lines.
- **Spell out acronyms once** (SMC, DDC) or link them.

## How to check

### Static

Read the first screen aloud. Strike every adjective and see what remains. Search for the words above. Check that each bullet could be proven false. Look for any paragraph over four lines. Run [RM-28](../playbook/12-checklist.md#rm-28).

### Dynamic

Give the page to someone unfamiliar and ask what is the product, what do I click, what happens if it fails. Their pauses are the edits.

## How to apply

Write the tagline last, three ways, then keep the one that names the category and platform. Write bullets as nouns. Turn every "easy to use" into the step that proves it. Rewrite each FAQ title as the words a user would type into the issue search box.

## Resources

- [Standard Readme: short description](https://github.com/RichardLitt/standard-readme/blob/main/spec.md) · [makeareadme](https://www.makeareadme.com) · [Awesome README](https://github.com/matiassingers/awesome-readme)
- [anatomy](01-anatomy.md) · [gallery index](../gallery/00-index.md)

## Playbook checks

[RM-01](../playbook/12-checklist.md#rm-01) · [RM-13](../playbook/12-checklist.md#rm-13) · [RM-18](../playbook/12-checklist.md#rm-18) · [RM-28](../playbook/12-checklist.md#rm-28)
