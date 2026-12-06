# How should the README show the product?

> **Category** · Foundations | **Stack** · GitHub Markdown, PNG, GIF, SVG | **Lifetime** · Until the UI changes

## Profile

The hero image is the most expensive and most valuable thing in a README. For a visual product it replaces the feature list: a visitor can tell in two seconds whether it is what they want. The studied READMEs fall into four hero styles.

| Style | Example | Notes |
|---|---|---|
| Composite of real UI on a wallpaper | [Stats](../gallery/exelban-stats.md): a 1920x81 menu bar strip plus a 1920x944 sheet of every popup | Shows everything at once, two images |
| Annotated screenshot | [Ice](../gallery/ice.md): menu bar with coloured Hidden, Always Hidden and Visible labels over the settings window | One image teaches the model |
| Tiny interaction GIF | [Hidden Bar](../gallery/hidden-bar.md): 960x240, about 100 KB | Shows the click, costs almost nothing |
| Product shot of the settings | [Rectangle](../gallery/rectangle.md), [MonitorControl](../gallery/monitorcontrol.md) | Fine when the UI is the value |
| Generated image | [AltTab](../gallery/alt-tab.md): an SVG built by a script, with live counts | The whole README is the image: see weaknesses below |
| None | [Karabiner-Elements](../gallery/karabiner-elements.md), [Zed](../gallery/zed.md), [IINA](../gallery/iina.md) | A wasted opportunity for visual products |

A hero should show the product doing its job, not a logo on a gradient. For a menu bar app that means the menu bar itself.

## Patterns

**Bad ❌** One 3 MB full-screen capture with the wallpaper and unrelated windows, no alt text, hosted on a third-party site.

~~~markdown
![](https://i.imgur.com/abcd.png)
~~~

**Good ✅** A cropped, intentionally composed image with a descriptive alt text, sized by attribute, in light and dark where the UI differs.

~~~html
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-dark.png">
    <img alt="Menu bar showing CPU, memory and network widgets, with the CPU popup open" src="docs/img/hero-light.png" width="800">
  </picture>
</p>
~~~

## Details that matter

**Light and dark.** `<picture>` with `prefers-color-scheme` is supported on GitHub. [GitHub changelog](https://github.blog/changelog/2022-05-19-specify-theme-context-for-images-in-markdown-beta/) Used by [Excalidraw](../gallery/excalidraw.md) for its banner and by [uv](../gallery/uv.md) for its benchmark chart. [Supabase](../gallery/supabase.md) uses the older `#gh-light-mode-only` and `#gh-dark-mode-only` URL fragments on two images. Prefer `<picture>` for new work. Use it only where the image would otherwise look bad on the other theme: a transparent PNG logo or a chart. macOS screenshots with their own window chrome work on both.

**Width.** GitHub's content column is roughly 900 px wide on desktop. Specify `width` so a 2x image renders sharp: [MonitorControl](../gallery/monitorcontrol.md) ships 1648 px images displayed at 824; [Stats](../gallery/exelban-stats.md) ships 1920 px images at full column width. Several screenshots side by side go at 390 to 420 px each ([MonitorControl](../gallery/monitorcontrol.md), [Mos](../gallery/mos.md)).

**Weight.** Hero PNG under about 1 MB (Stats' wider one is about 0.8 MB); GIF under about 1 MB. [Hidden Bar's](../gallery/hidden-bar.md) 100 KB GIF is the benchmark. Long demos belong in a video: [AeroSpace](../gallery/aerospace.md) links a 91 second video; [lazygit](../gallery/lazygit.md) embeds a `<video>` element of an uploaded file.

**Alt text.** Describe what the image shows, one sentence. "Stats" tells a screen reader nothing ([Stats](../gallery/exelban-stats.md) uses it for both heroes). [AltTab](../gallery/alt-tab.md) gives its SVG a title and description element and `role="img"`, and [Excalidraw](../gallery/excalidraw.md) writes a full-sentence alt for its banner. GitHub's guidance: alt text is a short text equivalent of the information in the image. [GitHub docs](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax)

**Hosting.** Choose one of three and be consistent.
- *In the repository*, linked relatively (`docs/img/hero.png`). GitHub rewrites relative paths per branch, and clones keep working. [MonitorControl](../gallery/monitorcontrol.md), [Ice](../gallery/ice.md) icon, [Mos](../gallery/mos.md).
- *On the project's own CDN or site.* Images can change without a commit. [Stats](../gallery/exelban-stats.md), [IINA](../gallery/iina.md).
- *Uploaded to GitHub* (`user-attachments`). Easy, but the file is invisible to the repository and hard to regenerate. [Rectangle](../gallery/rectangle.md), [Ice](../gallery/ice.md) banner.

Avoid third-party image hosts: [bat](../gallery/bat.md) uses imgur for all its screenshots, which ties the README to a host the project does not control.

**Layout tricks.** Center with `<p align="center">` or `<div align="center">`; GitHub's sanitizer removes `style` attributes, so the inline-style centering in [NetNewsWire](../gallery/netnewswire.md) is dropped. Put four screenshots in a two-column table with caption cells ([Mos](../gallery/mos.md)). Float a demo beside the bullets with `align="right"` ([Starship](../gallery/starship.md)). Put a small GIF beside a tip ([Gifski](../gallery/gifski.md)).

**Generated versus hand-made.** A hand-made composite looks best but rots when the UI changes. Generated images (a script that renders an SVG, or a test that captures screenshots) stay true. [AltTab](../gallery/alt-tab.md) regenerates its README SVG from a script and updates the counts at release time. See [keeping it true](../cross-cutting/10-keeping-it-true.md).

**Don't make the README only an image.** [AltTab](../gallery/alt-tab.md) shows it can look great, but nothing on the page can be searched, copied or read without images, and install and requirements are absent from text. Keep an install command in real text.

## How to check

### Static

List every image: path or URL, pixel size, byte size, alt text. Flag any over 1 MB, any without alt text, any on a host the project does not control, and any `style=` attribute.

### Dynamic

View on github.com in light and dark theme, at desktop width and in a phone-width window. Check that nothing is cropped, text in the image is readable at displayed size, and the page loads without a visible delay.

## How to apply

For a menu bar app: capture the menu bar strip with the widgets in two or three styles and one or two popups, on a neutral or colourful wallpaper, composite them into a single 1600 to 1920 px wide image, export PNG, and display at the column width. Add a second image only if the first cannot show the main interaction; in that case a GIF under 1 MB is the second. Name files by purpose (`hero-light.png`, `hero-dark.png`). Keep source files (Figma, Keynote) out of the README folder but under version control somewhere.

## Resources

- [GitHub docs: images, picture, alerts](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax) · [GitHub changelog: theme context for images](https://github.blog/changelog/2022-05-19-specify-theme-context-for-images-in-markdown-beta/)
- [GitHub-flavoured Markdown techniques](03-gfm-techniques.md) · [anatomy](01-anatomy.md)

## Playbook checks

[RM-02](../playbook/12-checklist.md#rm-02) · [RM-03](../playbook/12-checklist.md#rm-03) · [RM-14](../playbook/12-checklist.md#rm-14) · [RM-24](../playbook/12-checklist.md#rm-24) · [RM-29](../playbook/12-checklist.md#rm-29)
