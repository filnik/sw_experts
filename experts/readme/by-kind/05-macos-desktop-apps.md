# What does a macOS or desktop app README owe its users?

> **Category** · By kind | **Stack** · macOS apps (menu bar, utility, background agent), desktop apps in general | **Lifetime** · Every macOS release

## Profile

A desktop app asks the reader for more trust than a library does: it runs outside the sandbox of a package manager, often asks for system permissions, and sometimes installs a privileged helper. The README has to answer five practical questions before the user opens the app: can I get it safely, will it run on my Mac, what will it ask for, how do I fix it when it misbehaves, and how do I remove it.

| Question | Where answered | Best examples |
|---|---|---|
| Is this the real app? | Official downloads line, impostor warning | [Maccy](../gallery/maccy.md), [Pearcleaner](../gallery/pearcleaner.md), [Hidden Bar](../gallery/hidden-bar.md) |
| How do I get it? | Install: DMG permalink, `brew install --cask`, App Store | [Stats](../gallery/exelban-stats.md), [Rectangle](../gallery/rectangle.md), [LinearMouse](../gallery/linearmouse.md) |
| Will macOS block it? | Gatekeeper and notarization note, only when relevant | [AeroSpace](../gallery/aerospace.md) |
| Will it run on my Mac? | Requirements and last-supported versions | [Rectangle](../gallery/rectangle.md), [KeepingYouAwake](../gallery/keepingyouawake.md), [Karabiner-Elements](../gallery/karabiner-elements.md) |
| What will it ask for? | Permissions: what, where, why, what if denied | [MonitorControl](../gallery/monitorcontrol.md), [Pearcleaner](../gallery/pearcleaner.md), [Mos](../gallery/mos.md) |
| What goes wrong? | FAQ titled by symptom | [Stats](../gallery/exelban-stats.md), [Rectangle](../gallery/rectangle.md), [Maccy](../gallery/maccy.md) |
| What does it send out? | Privacy and network statement | [Stats](../gallery/exelban-stats.md) |
| How do I remove it? | Uninstall | [Stats](../gallery/exelban-stats.md), [Rectangle](../gallery/rectangle.md) |

## Patterns

**Bad ❌** Install says "download and run", the app silently needs Accessibility, and a reader whose menu bar icon is missing finds nothing.

~~~markdown
## Installation
Download the latest release and run it.
~~~

**Good ✅** Install, requirements and the one permission are explicit. The failure the user will hit has a titled entry.

~~~markdown
## Installation
Download [`App.dmg`](https://github.com/owner/app/releases/latest/download/App.dmg),
open it and move the app to Applications. Or:

    brew install --cask app

## Requirements
macOS 14 or newer, Apple Silicon and Intel. Older Mac: [v1.4](link).

## FAQs
### The menu bar icon does not appear
**Solution:** open **System Settings → Menu Bar** and switch **App** on.
~~~

## What great macOS READMEs do

**Install: a permalink, then Homebrew.** [Stats](../gallery/exelban-stats.md), [LinearMouse](../gallery/linearmouse.md) and [Mos](../gallery/mos.md) link `releases/latest/download/<fixed name>`; this works only if every release carries the same asset name. [Stats](../gallery/exelban-stats.md), [Rectangle](../gallery/rectangle.md), [Ice](../gallery/ice.md), [MonitorControl](../gallery/monitorcontrol.md) and [Maccy](../gallery/maccy.md) all add the cask command. Most write `brew install --cask <name>` ([Rectangle](../gallery/rectangle.md), [Ice](../gallery/ice.md)), which is unambiguous; [Stats](../gallery/exelban-stats.md) writes a bare `brew install stats`, so verify the command on a clean machine before copying either form.

**Each channel carries its caveat.** [eul](../gallery/eul.md) says its App Store build is out of date and lacks SMC features; [Hidden Bar](../gallery/hidden-bar.md) says its sandboxed store build cannot do everything on the newest macOS and describes the move from the store build to Homebrew; [Gifski](../gallery/gifski.md) offers a non-store build and says it updates once a year; [LocalSend](../gallery/localsend.md) says to prefer a store or package manager because the direct download has no auto-update.

**Gatekeeper: silent when notarized, explicit when not.** Of 21 desktop READMEs studied, only [AeroSpace](../gallery/aerospace.md) explains it: the app is not notarized, why, and that the Homebrew cask removes the quarantine attribute so no warning shows. [Hidden Bar](../gallery/hidden-bar.md) states that it is notarized outside the store. [Stats](../gallery/exelban-stats.md) says nothing because there is nothing to say. Rule: if the build is signed with Developer ID and notarized, do not add a Gatekeeper section; if it is not, add one alert with the reason and the exact steps (right-click Open, or the `xattr` command, or the cask).

**Impostor sites.** Popular apps get lookalike download sites. [Maccy](../gallery/maccy.md) opens with a WARNING naming the fake domains and the one real site; [Pearcleaner](../gallery/pearcleaner.md) does the same in a Website note; [Hidden Bar](../gallery/hidden-bar.md) lists its three official channels. If you have seen impostors, say so on line one.

**Permissions: name, why, where, what breaks.** [MonitorControl](../gallery/monitorcontrol.md) puts Accessibility in the numbered steps and says it is needed only for the Apple keyboard keys and can be skipped otherwise. [Mos](../gallery/mos.md) says Accessibility is needed to read and rewrite scroll events and links a fix page. [Pearcleaner](../gallery/pearcleaner.md) names Full Disk Access to search for files and a privileged helper for system folders. [Stats](../gallery/exelban-stats.md) puts Location Services in an FAQ: macOS requires it to read the Wi-Fi name, and without it the name shows Unknown with no prompt. Template per permission:

| Field | Example |
|---|---|
| Permission | Accessibility |
| What it enables | Reading and moving other apps' windows |
| Where to grant | System Settings → Privacy & Security → Accessibility |
| If denied | Shortcuts do nothing; window actions fail silently |
| Reset | `tccutil reset All <bundle id>` ([Rectangle](../gallery/rectangle.md)) |

Permissions are tied to the code signing identity: a self-built copy has to be granted again and System Settings may not refresh its list ([Karabiner-Elements](../gallery/karabiner-elements.md); [Rectangle](../gallery/rectangle.md) builds debug copies under a different bundle id for the same reason).

**Privileged helpers and administrator rights.** Say that the app installs one, what it does, and what removal needs. [Pearcleaner](../gallery/pearcleaner.md) lists it under Requirements; [Stats](../gallery/exelban-stats.md) says its uninstall script needs administrator rights to remove the SMC helper. Do not hide this in the contributor section. For the security side of helpers see the [security panel](../../security/macos-native-security/65-root-daemon-hygiene.md).

**Requirements: minimum, architecture and the last version for older Macs.** [Rectangle](../gallery/rectangle.md) links the last release for 10.15 to 13 and for 10.13 to 10.14. [KeepingYouAwake](../gallery/keepingyouawake.md) and [Gifski](../gallery/gifski.md) give a short list of version to minimum macOS. [Karabiner-Elements](../gallery/karabiner-elements.md) lists supported macOS versions with Intel and Apple Silicon support per version. [MonitorControl](../gallery/monitorcontrol.md) uses a table. [Stats](../gallery/exelban-stats.md) adds that beta macOS releases are unsupported. If the app needs a new API, say why in one line ([Ice](../gallery/ice.md), [eul](../gallery/eul.md)).

**Updates.** Say how the app updates: built-in (Sparkle, as credited by [Rectangle](../gallery/rectangle.md)), Homebrew autoupdate ([AeroSpace](../gallery/aerospace.md) prefers the cask for this), the App Store, or manually ([LocalSend](../gallery/localsend.md)). One line, near install.

**Uninstall.** Most READMEs omit it; two do it well. [Stats](../gallery/exelban-stats.md): one command running a script shipped in the app bundle, which also removes the helper. [Rectangle](../gallery/rectangle.md): quit and trash the app, `defaults delete <bundle id>`, and for the cask `brew uninstall --zap`, in a TIP. A complete answer covers the app, preferences, login item, helper and caches.

**Privacy.** [Stats](../gallery/exelban-stats.md) has an External API entry: no telemetry, plus the three hosts it calls and for what, with the effect of blocking them. [Maccy](../gallery/maccy.md) lists secure and private as a feature and shows which pasteboard types it ignores. If an app watches the keyboard, clipboard, screen or files, say what is stored and where.

**FAQ from real issues.** [Stats](../gallery/exelban-stats.md) adds an entry whenever an issue repeats (macOS 26 hides menu bar icons until allowed in System Settings → Menu Bar; desktop widgets need a switch; sensors are not cores). Each has a title in the user's words, a short cause, and a bold **Solution:** with the exact path. Menu bar apps share a few recurring ones: how to reorder icons (hold ⌘ and drag, in [Stats](../gallery/exelban-stats.md) and [Hidden Bar](../gallery/hidden-bar.md)), icon missing, high CPU, Wi-Fi name, login item.

**Menu-bar-specific first steps.** Say where the app lives: "a brightness symbol in the macOS menu bar" ([MonitorControl](../gallery/monitorcontrol.md)); "click the arrow icon to hide, again to show" ([Hidden Bar](../gallery/hidden-bar.md)). Mention the notch if the app can be hidden by it.

**Shortcuts and gestures.** A numbered, key-by-key list with `<kbd>` ([Maccy](../gallery/maccy.md)) or a small table ([Rectangle](../gallery/rectangle.md) snap areas). Show the default; say where to change it.

## How to check

### Static

Open the README and tick the eight questions in the Profile table. For each permission in the app's Info.plist usage strings and entitlements, find its README line. Compare the stated minimum macOS with the deployment target and with the `LSMinimumSystemVersion` of the shipped build. Confirm the DMG asset name in the latest release matches the permalink. Run [RM-06 to RM-12](../playbook/12-checklist.md#rm-06).

### Dynamic

On a clean user account or a clean VM: download using only the README, open the app, and note every dialog, warning and missing icon. Follow the uninstall steps and check for leftovers (`~/Library/Preferences`, login items, `/Library/PrivilegedHelperTools`). Spot-check the minimum macOS on the oldest supported version.

## How to apply

Use the [menu bar app template](../playbook/13-template-macos-menubar.md). Keep the first screen to icon, hero and one sentence, then Installation, Requirements, Features, FAQs. Add a Permissions section only if there are more than two; otherwise use FAQ entries. Link developer notes ([Karabiner-Elements](../gallery/karabiner-elements.md)'s build guide is the cautionary example of 100 lines in the README) to `BUILDING.md`.

## Resources

- Apple: [Notarizing macOS software](https://developer.apple.com/documentation/security/notarizing_macos_software_before_distribution) · [Homebrew cask docs](https://docs.brew.sh/Cask-Cookbook)
- [Stats gallery entry](../gallery/exelban-stats.md) · [anatomy](../foundations/01-anatomy.md) · [what to move out](../cross-cutting/08-what-to-move-out.md)

## Playbook checks

[RM-06](../playbook/12-checklist.md#rm-06) · [RM-07](../playbook/12-checklist.md#rm-07) · [RM-08](../playbook/12-checklist.md#rm-08) · [RM-09](../playbook/12-checklist.md#rm-09) · [RM-10](../playbook/12-checklist.md#rm-10) · [RM-11](../playbook/12-checklist.md#rm-11) · [RM-12](../playbook/12-checklist.md#rm-12) · [RM-16](../playbook/12-checklist.md#rm-16) · [RM-17](../playbook/12-checklist.md#rm-17)
