# README template for a macOS menu bar app

> **Category** · Playbook | **Stack** · macOS menu bar apps distributed as a DMG, with Homebrew | **Lifetime** · Copy once, then maintain

## Profile

The template is a distillation of the shared structure in [Stats](../gallery/exelban-stats.md), [Ice](../gallery/ice.md), [MonitorControl](../gallery/monitorcontrol.md), [Maccy](../gallery/maccy.md) and [Hidden Bar](../gallery/hidden-bar.md): icon, one composite hero, one sentence, install, requirements, a short feature list, a symptom-titled FAQ, a privacy line, a few project lines. About 80 to 110 lines when filled in: past that, move features, screenshots and FAQ entries to `docs/`. The owner (6/12) found a 177-line README with a centered 128 px icon too long, and the icon alone on its row a waste of the first screen: the icon sits beside the title, and the README keeps the hero, install, a short feature list, what it doesn't do, three FAQ entries, privacy and support. Replace every `<...>`, delete sections with no evidence, and keep the headings that other files link to.

Stats is the quality reference: no badge row, one wide menu bar strip and one sheet of popups on a coloured wallpaper, a flat outline, and a FAQ that grows from issues. The template follows that and adds two things the Stats README leaves out: a one-line first-steps section and an alt text for each image.

## Patterns

**Bad ❌** Placeholder text left in, a DMG link with a version in its name, a hero that is a window on a white desktop.

**Good ✅** Real asset name, real permission path, hero image composed on purpose.

## The template

Copy everything between the fences. Notes follow after.

~~~~markdown
# <img src="docs/img/icon.png" width="40" align="absmiddle" alt=""> <App name>

<!-- hero: replace with a composite of the menu bar strip and the popups, 1600-1920 px wide, under 1 MB -->
[![<One sentence describing the image: widgets in the menu bar and the open popups>](docs/img/hero.png)](https://github.com/<owner>/<repo>/releases)

<Category> for your macOS menu bar.

## Installation

Download [`<App>.dmg`](https://github.com/<owner>/<repo>/releases/latest/download/<App>.dmg), open it and move the app to Applications.

Or install with [Homebrew](https://brew.sh):

```sh
brew install --cask <cask-name>
```

### Uninstall

```sh
sh /Applications/<App>.app/Contents/Resources/Scripts/uninstall.sh
```

<!-- Say what needs administrator rights (helper, login item). Delete this note when it does not apply. -->

## Requirements

<App> supports macOS <min> and newer, on Apple Silicon and Intel. Beta releases of macOS are not supported.
For older systems use [<version>](https://github.com/<owner>/<repo>/releases/tag/<tag>).

## Features

- <Capability one>
- <Capability two>
- <Capability three>
- <Capability, marked as "(not maintained)" if true>

## First steps

Click the <App> icon in the menu bar and choose <what to choose>. Open <Settings path> to <the one setting most people change>.

## FAQs

### The menu bar icon does not appear
<Cause in one or two sentences, with the macOS version.>

**Solution:** open **System Settings → <path>** and toggle **<App>** on.

### <Feature> shows <wrong value>
<Permission cause.>

**Solution:** open **System Settings → Privacy & Security → <Permission>**, toggle **<App>** on, then quit and reopen <App>.

### How do I change the order of the menu bar icons?
The menu bar order is set by macOS. Hold ⌘ (Command) while dragging the icon to its new position.

### <App> crashes
Install the [latest release](https://github.com/<owner>/<repo>/releases/latest) and try again. If it still crashes, look for it in [existing issues](https://github.com/<owner>/<repo>/issues?q=is%3Aissue) and add your details; if it is new, file a [bug report](https://github.com/<owner>/<repo>/issues/new?template=bug_report.yml) with your Mac model, macOS version, <App> version and the crash log.

More answers in the [FAQ](docs/FAQ.md). How each part works is in the [user guide](docs/README.md).

## Privacy

<App> does not collect telemetry or analytics. The only network requests it makes are:

- `<host>`: update checks
- `<host>`: <purpose>

Block them with a network filter if you prefer; <effect>.

## Supported languages

English, <Language> (thanks to [<handle>](https://github.com/<handle>)), <Language> (thanks to [<handle>](https://github.com/<handle>)).
Help by adding a language or improving a translation: <link to the platform or the strings file>.

## Contributing

<One or two sentences: open an issue first, or pull requests are welcome. Say what is not accepted.> See [CONTRIBUTING.md](CONTRIBUTING.md) and [BUILDING.md](BUILDING.md).

## License

[<License>](LICENSE)
~~~~

## Notes on each part

- **Title and icon.** `<p align="center">` centers; do not use `style`. The icon links to the Releases page, as in [Stats](../gallery/exelban-stats.md).
- **Hero.** One image can show strip plus popups; keep to two at most. Light and dark variants only if the image needs them: [visuals guide](../foundations/02-visuals.md). The alt text states the content, not the product name.
- **One sentence.** Same as the GitHub description. "Category for your macOS menu bar" is the Stats pattern; keep it to one line.
- **Install.** Permalink requires a fixed asset name in every release. Check the cask name with `brew info --cask <name>`. Add an App Store line or a not-notarized alert only if true ([AeroSpace](../gallery/aerospace.md) for the latter).
- **Uninstall.** Ship the script in the bundle as Stats does, or list the `defaults delete` and `brew uninstall --zap` steps ([Rectangle](../gallery/rectangle.md)). Name the helper if there is one.
- **Requirements.** Must equal the deployment target.
- **Features.** Nouns, one line, at most ten, verified against the settings screens.
- **First steps.** Not in Stats; borrowed from the usage text in [MonitorControl](../gallery/monitorcontrol.md) and [Hidden Bar](../gallery/hidden-bar.md).
- **Docs and FAQ.** The template's README always comes with `docs/README.md` (an index of the user guide in `docs/guide/` and the developer docs) and the full `docs/FAQ.md`; the README's FAQ keeps the four to six most common entries ([procedure, step 6](11-procedure.md), RM-35, RM-36).
- **FAQs.** Keep headings stable if issue forms link them (`#faqs`). Add an entry for each repeated issue; remove when fixed. Include the macOS version in version-gated entries.
- **Privacy.** List every host from the source. If the app watches the clipboard, keyboard or screen, say what is stored ([Maccy](../gallery/maccy.md)).
- **Permissions.** For more than two, add a Permissions section using the field table in the [macOS guide](../by-kind/05-macos-desktop-apps.md).
- **Optional alerts.** At most two: an impostor warning on line one ([Maccy](../gallery/maccy.md)) and a status notice ([Pearcleaner](../gallery/pearcleaner.md)).
- **Badges.** None by default. If wanted: latest release, platform and minimum macOS, license.
- **Funding.** Use `.github/FUNDING.yml`, not the README.
- **Developer material.** Never in this file.

## Detection

A filled template still fails when: the hero is a placeholder, a permission is missing, the DMG name differs from the release asset, the FAQ has no entry from the issue tracker, or the minimum macOS differs from the deployment target. Run [RM-01 to RM-12](12-checklist.md#rm-01), [RM-16](12-checklist.md#rm-16) and [RM-17](12-checklist.md#rm-17).

## How to apply

Follow the [procedure](11-procedure.md). Fill in install, requirements and FAQ first. Write the sentence last. Do not copy any FAQ text from another project: write entries from your own issue tracker.

## Resources

- [Stats gallery entry](../gallery/exelban-stats.md) · [macOS apps guide](../by-kind/05-macos-desktop-apps.md) · [checklist](12-checklist.md)
