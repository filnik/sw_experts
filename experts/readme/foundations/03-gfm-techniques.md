# Which GitHub Markdown features help, and which bite?

> **Category** · Foundations | **Stack** · GitHub-flavoured Markdown with sanitized HTML | **Lifetime** · Every render

## Profile

GitHub renders README Markdown plus a sanitized subset of HTML. Anything that is not in that subset is dropped silently, which is the source of most "it looked fine in my editor" bugs. Verify every technique below on github.com, not in an editor preview.

| Technique | Use for | Seen in |
|---|---|---|
| `<p align="center">`, `<div align="center">` | Centering icon, title, badges | [IINA](../gallery/iina.md), [Ice](../gallery/ice.md), [Mos](../gallery/mos.md), [Starship](../gallery/starship.md) |
| `<img width="...">` | Sizing images | [Stats](../gallery/exelban-stats.md), [MonitorControl](../gallery/monitorcontrol.md) |
| `<picture>` with `prefers-color-scheme` | Light and dark images | [Excalidraw](../gallery/excalidraw.md), [uv](../gallery/uv.md) |
| Alerts `> [!NOTE]` | One critical callout | [Rectangle](../gallery/rectangle.md), [IINA](../gallery/iina.md), [Maccy](../gallery/maccy.md), [AeroSpace](../gallery/aerospace.md) |
| `<details>` and `<summary>` | Per-OS install, long optional detail | [Starship](../gallery/starship.md), [Pearcleaner](../gallery/pearcleaner.md) |
| Tables | Compatibility, download matrix, ports | [LocalSend](../gallery/localsend.md), [MonitorControl](../gallery/monitorcontrol.md), [Rectangle](../gallery/rectangle.md) |
| `<kbd>` | Shortcuts | [Maccy](../gallery/maccy.md), [Gifski](../gallery/gifski.md) |
| Task lists `- [x]` | Shipped versus planned | [Ice](../gallery/ice.md), [Supabase](../gallery/supabase.md) |
| Reference-style links | Wide tables of links | [LocalSend](../gallery/localsend.md) |
| Relative links and image paths | Everything inside the repository | [Ice](../gallery/ice.md), [Mos](../gallery/mos.md) |
| Hidden comments `<!-- -->` | Maintainer notes, generated markers | [AltTab](../gallery/alt-tab.md) SVG markers |

## Patterns

**Bad ❌** Alerts stacked, one inside a list, centering by inline style, a heading that will not link.

~~~markdown
> [!WARNING]
> Not notarized.
> [!NOTE]
> Also in beta.
<img src="icon.png" style="display:block;margin:auto">
## Install & Setup (macOS)
~~~

**Good ✅** One alert, centering by attribute, a heading with a predictable anchor.

~~~markdown
> [!NOTE]
> The app is not notarized. Homebrew removes the quarantine flag for you.

<p align="center"><img src="icon.png" width="120" alt="App icon"></p>

## Installation
~~~

## Rules and pitfalls

**Alerts.** Five types: NOTE, TIP, IMPORTANT, WARNING, CAUTION. GitHub's own guidance is to use them only when crucial, one or two per page, never consecutively, and never nested inside other elements. [GitHub docs](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax) Good uses: [Maccy](../gallery/maccy.md) warns about fake websites; [IINA](../gallery/iina.md) warns about nightly builds; [AeroSpace](../gallery/aerospace.md) explains notarization; [Pearcleaner](../gallery/pearcleaner.md) names required permissions. [Pearcleaner](../gallery/pearcleaner.md) uses three alerts and a quote block in a short file, which is already enough to stop any of them standing out.

**Anchors.** A heading's anchor is the lower-cased text with spaces turned into hyphens and punctuation removed. Editing a heading, or reordering duplicates, changes the anchor and breaks every link to it. [GitHub docs](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax) [Stats](../gallery/exelban-stats.md) links `#faqs`, `#requirements` and `#fan-control` from its issue forms, so those headings are an interface. Emoji in a heading makes the anchor awkward: [Starship](../gallery/starship.md) links `#🚀-installation`. Custom anchors (`<a name="...">`) work but do not appear in the outline. Prefix them with a unique name.

**Relative links.** Link files in the same repository relatively (`docs/CONTRIBUTING.md`); GitHub rewrites per branch and clones keep working. Link text must stay on one line, or the link breaks. [GitHub docs](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax) Use absolute `releases/latest/download/<file>` URLs for the download, since that is not a path in the repository ([LinearMouse](../gallery/linearmouse.md), [Stats](../gallery/exelban-stats.md)).

**`<details>`.** Leave a blank line after `<summary>` and before `</details>`, or Markdown inside will not render. Use it to hide choices the reader makes once: the operating system ([Starship](../gallery/starship.md) uses 15 blocks). Do not hide the primary download: [Pearcleaner](../gallery/pearcleaner.md) puts Download in a collapsed block, which costs a click on the main task.

**Tables.** Fine for compatibility, ports and channels. Avoid wide HTML tables of links: [Supabase](../gallery/supabase.md) uses one that overflows on a phone. Reference-style links (`[Winget][]` with definitions at the end) keep a table source readable ([LocalSend](../gallery/localsend.md)).

**HTML that is dropped.** `style`, `class`, `<script>`, `<iframe>`, and most layout attributes. `align`, `width` and `height` on `img`, `<kbd>`, `<br>`, `<sup>`, `<details>`, `<picture>`, and `<video src>` for uploaded files work. [lazygit](../gallery/lazygit.md) plays an uploaded video with `<video controls>`. [NetNewsWire](../gallery/netnewswire.md) uses an inline style that GitHub removes.

**Limits.** GitHub truncates rendered README content beyond 500 KiB and picks the README from `.github`, then the root, then `docs`. [GitHub docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) A custom README in `.github` hides the root one.

**Setext headings.** [ripgrep](../gallery/ripgrep.md) and [fzf](../gallery/fzf.md) use underlined headings. They render fine; ATX (`##`) is easier to diff and lint.

**Generated tables of contents.** `<!-- vim-markdown-toc -->` markers ([Maccy](../gallery/maccy.md), [fzf](../gallery/fzf.md)) get stale unless you regenerate. GitHub already shows an outline menu on the rendered file, so skip it under about 100 lines.

**Badges.** Each badge is a request to a third-party service, often shields.io: `img.shields.io/badge/<label>-<message>-<color>` for static ones, and endpoint badges that read a JSON file you host ([Zed](../gallery/zed.md)). [Shields.io](https://shields.io/badges/static-badge) Keep to a handful that answer a visitor's question: latest version, platform and minimum OS, license, build. [Hammerspoon](../gallery/hammerspoon.md) has six where two count downloads and two show versions; [Tauri](../gallery/tauri.md) has eight. For a macOS app, three to five is plenty ([MonitorControl](../gallery/monitorcontrol.md) four, [LinearMouse](../gallery/linearmouse.md) three). [Stats](../gallery/exelban-stats.md) has none.

**Keyboard keys and symbols.** Use `<kbd>` and the real symbols (⌘ ⌥ ⇧) as [Maccy](../gallery/maccy.md) does; spell out the key name once beside the symbol for people who do not read the glyphs.

## How to check

### Static

Search the source for `style=`, `<script`, `<iframe`, `[!`, `<details`, `<summary>` and for headings that are linked from elsewhere. Count alerts. Confirm each `<details>` has blank lines inside.

### Dynamic

Render on github.com in a draft branch or a gist and compare to the intended layout in both themes. Click every anchor in the contents list and every `#` link from issue forms. Run a link checker: see [keeping it true](../cross-cutting/10-keeping-it-true.md).

## How to apply

Use plain Markdown by default. Reach for HTML only for centering, image size, `<picture>` and `<details>`. Allow at most two alerts. Never rename a heading without searching the repository for its anchor, including `.github/` forms and docs.

## Resources

- [GitHub basic writing and formatting syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax) · [collapsed sections](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections) · [Shields.io static badge](https://shields.io/badges/static-badge)
- [visuals](02-visuals.md) · [gallery: GitHub docs](../gallery/github-docs.md) · [gallery: Shields.io](../gallery/shields-io.md)

## Playbook checks

[RM-04](../playbook/12-checklist.md#rm-04) · [RM-25](../playbook/12-checklist.md#rm-25) · [RM-26](../playbook/12-checklist.md#rm-26) · [RM-31](../playbook/12-checklist.md#rm-31)
