# Rectangle

> **Category** · Gallery | **Kind** · macOS app (window manager) | **Studied** · 2026-12-06

**Source** · https://raw.githubusercontent.com/rxhanson/Rectangle/HEAD/README.md · repository https://github.com/rxhanson/Rectangle · fetched 2026-12-06
**Length** · 259 lines, ~3,100 words

## Above the fold

H1, a language switcher line (English plus Simplified Chinese), one sentence naming Spectacle as ancestor, then a single 1224x1620 screenshot of the Shortcuts settings tab with a glyph per window action. No badges, no logo.

## Outline

System Requirements > Installation > How to use it (snap-area table, then feature sub-sections) > Terminal commands > Differences with Spectacle > Common Known Issues > Troubleshooting > View Debug Logging > Import and export JSON > Preferences storage > Uninstallation > Contributing > Credits

## Strengths

- Requirements come before install and link the last release for each older macOS range.
- A snap-area table (gesture to result) explains the one thing that is not self-evident.
- Known issues are written as the symptom a user would search for, each with a cause and a fix.
- Troubleshooting offers a ladder from cheap to expensive, ending in an Accessibility reset via `tccutil`.
- Uninstall is real: trash the app, delete the defaults, and a TIP alert covers the Homebrew `--zap` flag.

## Tricks worth stealing

- Put the permission reset command next to the symptom it cures.
- Option-click a menu item to reveal debug logging, and say so in the README.

## Weaknesses

- About 3,100 words: the tiling and stacking sub-sections read like a spec and belong in docs/.
- The only picture is the settings window, not the product doing something.
- Contributing and developer notes are mixed into the user flow.

[Gallery index](00-index.md)
