# What does a library or framework README owe a developer?

> **Category** · By kind | **Stack** · Libraries, frameworks, platforms, component kits | **Lifetime** · Every major version

## Profile

A developer arriving at a library README asks: what problem does it solve, what does the smallest working code look like, how do I install it, and is it alive. The README is a landing page; the API reference lives elsewhere. Standard Readme (the one spec in the study) fits libraries best: short description, install, usage, API, contributing, license. [spec](https://github.com/RichardLitt/standard-readme/blob/main/spec.md)

| Element | Examples |
|---|---|
| One-line category plus design stance | [shadcn/ui](../gallery/shadcn-ui.md) (set of components you own and customize), [Bubble Tea](../gallery/bubbletea.md) (Elm Architecture for terminal apps) |
| Demo | [Bubble Tea](../gallery/bubbletea.md) example GIF, [Excalidraw](../gallery/excalidraw.md) banner |
| Install | One line: [Bubble Tea](../gallery/bubbletea.md) `go get`, [Tauri](../gallery/tauri.md) one npm command |
| Smallest working example | [Bubble Tea](../gallery/bubbletea.md) tutorial, [Supabase](../gallery/supabase.md) per-language clients |
| Support table | [Tauri](../gallery/tauri.md) platforms, [Supabase](../gallery/supabase.md) client libraries |
| Where to ask | [Supabase](../gallery/supabase.md): each channel with Best for |

## Patterns

**Bad ❌** The README explains the architecture for 200 lines before showing how to call the library.

**Good ✅** Install and the smallest working program come within the first screen or two. Everything else links out.

~~~markdown
# tool
A parser for X, in Go.

    go get example.com/tool

    out, err := tool.Parse(input)

[Docs](https://example.com/docs) · [Examples](examples/) · [Changelog](CHANGELOG.md)
~~~

## What great library READMEs do

**They state the design stance in the first sentence.** [shadcn/ui](../gallery/shadcn-ui.md) puts its one idea in bold: use this to build your own component library. [Bubble Tea](../gallery/bubbletea.md) names its architecture. [Tauri](../gallery/tauri.md) says tiny, fast binaries for all major operating systems.

**They show a demo before the install.** [Bubble Tea](../gallery/bubbletea.md) uses a full-width GIF; [Excalidraw](../gallery/excalidraw.md) a light and dark banner; [uv](../gallery/uv.md) a captioned benchmark chart; [Supabase](../gallery/supabase.md) a dashboard screenshot. Where the library has no UI, a code sample plays that role.

**They give a Getting started that is one command.** [Tauri](../gallery/tauri.md) offers `npm create tauri-app@latest` after a prerequisites link; [Bubble Tea](../gallery/bubbletea.md) gives the install line right under the demo and a tutorial after.

**They keep reference in docs.** [shadcn/ui](../gallery/shadcn-ui.md) is 17 lines and sends everything to the site; [Tauri](../gallery/tauri.md) explains that docs are mostly inline in code and a separate site. At that extreme the README is a signpost; [Zed](../gallery/zed.md) does the same for an app.

**They make support and compatibility scannable.** [Tauri](../gallery/tauri.md) has a platform and version table. [Supabase](../gallery/supabase.md) tells readers where to go for what: forum for building help, issues for bugs, email for infrastructure, Discord for sharing. [Excalidraw](../gallery/excalidraw.md) separates the npm package from the hosted app so users know which section applies.

**They list features with a link each.** [Supabase](../gallery/supabase.md) uses a checklist of products with a docs link per line; [Excalidraw](../gallery/excalidraw.md) uses emoji-led bullets with a bold name each.

**They reduce the badge row to answers.** For a library the useful badges are latest version (npm, crates, PyPI), CI status, license, and download count; [Excalidraw](../gallery/excalidraw.md) and [uv](../gallery/uv.md) stay near that. Sponsor, social and pledge badges ([Tauri](../gallery/tauri.md) has eight) add noise.

**They route adoption lists elsewhere.** Showcases ("in the wild", integrations) grow without bound: [Bubble Tea](../gallery/bubbletea.md) and [Ollama](../gallery/ollama.md) both end with lists longer than the rest of the file. Move them to a docs page.

## Versioning and compatibility

State the supported language or runtime versions and the platform floor ([Tauri](../gallery/tauri.md) platforms table). If there is a major migration, add one alert pointing to the guide. If an old major is in maintenance, say so near the top: Hammerspoon-style status notices ([Hammerspoon](../gallery/hammerspoon.md)) apply to libraries too.

## How to check

### Static

Find the smallest code sample and check that it is complete: imports, setup, one call and visible output. Check that the install command exists in the package registry under that name and version. Run [RM-33](../playbook/12-checklist.md#rm-33) and [RM-22](../playbook/12-checklist.md#rm-22).

### Dynamic

Paste the install command and the example into an empty project and run them. Treat a failure as a README bug. Run the example in CI if it can be done cheaply: see [keeping it true](../cross-cutting/10-keeping-it-true.md).

## How to apply

Use the library skeleton in the [procedure](../playbook/11-procedure.md#skeletons). Write the example first, then the tagline. Keep API detail to links. If the library has a design stance that differs from alternatives, put it in the first two sentences and link a comparison page rather than a table of named competitors.

## Resources

- [Standard Readme](https://github.com/RichardLitt/standard-readme) · [Tauri README](https://github.com/tauri-apps/tauri#readme) · [Supabase README](https://github.com/supabase/supabase#readme)
- [CLIs](06-clis.md) · [what to move out](../cross-cutting/08-what-to-move-out.md)

## Playbook checks

[RM-01](../playbook/12-checklist.md#rm-01) · [RM-04](../playbook/12-checklist.md#rm-04) · [RM-33](../playbook/12-checklist.md#rm-33)
