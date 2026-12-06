# README Expert

Use this panel to write or rewrite a README so it looks and reads like the best ones: a visitor knows what the product is in ten seconds, can install it in one minute, and finds the fix for the likely failures without opening an issue. The [resource index](../experts/readme/resource-index.md) covers 13 topics and 39 studied READMEs. For a task or symptom use the [decision matrix](readme-expert-decision-matrix.md). To write or rewrite one, open the [procedure](../experts/readme/playbook/11-procedure.md) and finish with the [checklist](../experts/readme/playbook/12-checklist.md).

The reference is [exelban/stats](../experts/readme/gallery/exelban-stats.md): about 160 lines, no badges, one composite hero of the menu bar and every popup, a flat outline, a symptom-titled FAQ that grows from issues, and a candid contribution policy. The panel generalises from 39 READMEs studied on 2026-12-06, 21 of them macOS or desktop apps.

## Competency map

| Competency | Read first | Work product |
|---|---|---|
| Decide what the first screen holds | [Anatomy](../experts/readme/foundations/01-anatomy.md) | Title, icon, hero, one sentence, install within about 40 lines |
| Make or choose the hero | [Visuals](../experts/readme/foundations/02-visuals.md) | One composed image or short GIF, alt text, light and dark if needed |
| Use GitHub Markdown safely | [GFM techniques](../experts/readme/foundations/03-gfm-techniques.md) | At most two alerts, correct HTML, stable anchors |
| Write plain, specific copy | [Tone and copy](../experts/readme/foundations/04-tone-and-copy.md) | Tagline, capability bullets, imperative steps |
| Cover a macOS or desktop app | [macOS and desktop apps](../experts/readme/by-kind/05-macos-desktop-apps.md) | Install, requirements, permissions, helper, uninstall, privacy, FAQ |
| Cover a CLI or library | [CLIs](../experts/readme/by-kind/06-clis.md) · [libraries](../experts/readme/by-kind/07-libraries.md) | First command or smallest example, collapsed install matrix |
| Trim and relocate | [What to move out](../experts/readme/cross-cutting/08-what-to-move-out.md) | A move table with destination files |
| Handle languages | [Translations](../experts/readme/cross-cutting/09-translations.md) | A supported-languages list or a maintained switcher |
| Keep it true | [Keeping it true](../experts/readme/cross-cutting/10-keeping-it-true.md) | Permalinks, dynamic badges, link check, release checklist line |
| Produce a README | [Procedure](../experts/readme/playbook/11-procedure.md) · [menu bar template](../experts/readme/playbook/13-template-macos-menubar.md) | A draft from evidence, plus a checklist result |

## Learning paths

- **Rewrite the README of a macOS menu bar app.** Read the [Stats entry](../experts/readme/gallery/exelban-stats.md), then [macOS apps](../experts/readme/by-kind/05-macos-desktop-apps.md). Gather facts per step 2 of the [procedure](../experts/readme/playbook/11-procedure.md): deployment target, release asset names, signing state, permissions from `Info.plist`, hosts from the source, the five most repeated issues. Fill the [template](../experts/readme/playbook/13-template-macos-menubar.md), compose the hero with the [visuals guide](../experts/readme/foundations/02-visuals.md), and run [RM-01 to RM-12](../experts/readme/playbook/12-checklist.md#rm-01).
- **Review an existing README.** Run the [checklist](../experts/readme/playbook/12-checklist.md) in order, reading the rendered page on github.com in light and dark. Report FAIL items with the line and the smallest fix; list OPEN items that need the owner. Use the [gallery](../experts/readme/gallery/00-index.md) to find a precedent for each fix.
- **Shrink a long README.** Start with the [move table](../experts/readme/cross-cutting/08-what-to-move-out.md): build, contributing, manual, install matrix, integrations. Keep the first-use path. Protect anchors linked from issue forms ([RM-31](../experts/readme/playbook/12-checklist.md#rm-31)).
- **Write a CLI or library README.** Choose the skeleton in the [procedure](../experts/readme/playbook/11-procedure.md#skeletons), then read [CLIs](../experts/readme/by-kind/06-clis.md) or [libraries](../experts/readme/by-kind/07-libraries.md). Test the install line and the first example in a clean container ([RM-32](../experts/readme/playbook/12-checklist.md#rm-32), [RM-33](../experts/readme/playbook/12-checklist.md#rm-33)).

## Routing boundaries

This panel writes and reviews README files. For the product's own site or landing page use the [UX/UI panel](ux-ui-expert.md). For the security of a privileged helper that the README must disclose use the [Security panel](security-expert.md); the README only states that the helper exists and what removal needs. For the wording of an in-app screen, no panel here applies. A README is documentation in the repository: API reference, full manuals and architecture belong in `docs/`, and this panel only says where to put them.
