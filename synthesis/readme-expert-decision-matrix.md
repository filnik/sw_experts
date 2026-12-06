# README Expert — decision matrix

Select one row, read its first question, then open the linked topic. Use the [procedure](../experts/readme/playbook/11-procedure.md) and [checklist](../experts/readme/playbook/12-checklist.md) for a full write or review.

## Task or symptom to topic

| What the user says | First question | Read | Check |
|---|---|---|---|
| "Write a README for my menu bar app" | What is the deployment target, the release asset name, the signing state and the permissions? | [05 macOS apps](../experts/readme/by-kind/05-macos-desktop-apps.md) · [13 template](../experts/readme/playbook/13-template-macos-menubar.md) | [RM-01](../experts/readme/playbook/12-checklist.md#rm-01) to [RM-12](../experts/readme/playbook/12-checklist.md#rm-12) |
| "README like Stats" | Which traits: composite hero, flat outline, symptom FAQ, no badges, stable anchors? | [Stats entry](../experts/readme/gallery/exelban-stats.md) · [01 anatomy](../experts/readme/foundations/01-anatomy.md) | [RM-02](../experts/readme/playbook/12-checklist.md#rm-02), [RM-16](../experts/readme/playbook/12-checklist.md#rm-16), [RM-31](../experts/readme/playbook/12-checklist.md#rm-31) |
| "Make the README look good" | What is on the first screen, and is there a hero? | [02 visuals](../experts/readme/foundations/02-visuals.md) · [03 GFM](../experts/readme/foundations/03-gfm-techniques.md) | [RM-02](../experts/readme/playbook/12-checklist.md#rm-02) to [RM-04](../experts/readme/playbook/12-checklist.md#rm-04) |
| "The README is too long" | Which sections serve a first-time user, a stuck user, or a contributor? | [08 move out](../experts/readme/cross-cutting/08-what-to-move-out.md) | [RM-22](../experts/readme/playbook/12-checklist.md#rm-22), [RM-23](../experts/readme/playbook/12-checklist.md#rm-23) |
| "Users keep asking the same question" | Which symptom, which macOS version, which fix, which issue? | [05 macOS apps](../experts/readme/by-kind/05-macos-desktop-apps.md) (FAQ) · [10 keeping it true](../experts/readme/cross-cutting/10-keeping-it-true.md) | [RM-16](../experts/readme/playbook/12-checklist.md#rm-16) |
| "macOS blocks the app" | Is the build signed and notarized? What does the install path do about quarantine? | [05 macOS apps](../experts/readme/by-kind/05-macos-desktop-apps.md) · [AeroSpace entry](../experts/readme/gallery/aerospace.md) | [RM-08](../experts/readme/playbook/12-checklist.md#rm-08) |
| "The app needs a permission" | What does it enable, where is it granted, what breaks if denied? | [05 macOS apps](../experts/readme/by-kind/05-macos-desktop-apps.md) | [RM-09](../experts/readme/playbook/12-checklist.md#rm-09) |
| "It installs a helper" | Does the README say so and what removal needs? | [05 macOS apps](../experts/readme/by-kind/05-macos-desktop-apps.md) · [Security panel](../synthesis/security-expert.md) | [RM-10](../experts/readme/playbook/12-checklist.md#rm-10), [RM-11](../experts/readme/playbook/12-checklist.md#rm-11) |
| "Fake download sites exist" | Which are the official channels? | [Maccy entry](../experts/readme/gallery/maccy.md) · [05 macOS apps](../experts/readme/by-kind/05-macos-desktop-apps.md) | [RM-08](../experts/readme/playbook/12-checklist.md#rm-08) |
| "Screenshots are out of date" | Can the hero be generated or hosted outside the markdown? | [10 keeping it true](../experts/readme/cross-cutting/10-keeping-it-true.md) · [AltTab entry](../experts/readme/gallery/alt-tab.md) | [RM-14](../experts/readme/playbook/12-checklist.md#rm-14), [RM-27](../experts/readme/playbook/12-checklist.md#rm-27) |
| "Dark mode looks wrong" | Which images need a dark variant? | [02 visuals](../experts/readme/foundations/02-visuals.md) | [RM-14](../experts/readme/playbook/12-checklist.md#rm-14) |
| "Add translations" | UI languages, or README files, and who maintains them? | [09 translations](../experts/readme/cross-cutting/09-translations.md) | [RM-21](../experts/readme/playbook/12-checklist.md#rm-21) |
| "Write a README for my CLI" | What is the one-liner and the first command? | [06 CLIs](../experts/readme/by-kind/06-clis.md) | [RM-32](../experts/readme/playbook/12-checklist.md#rm-32), [RM-34](../experts/readme/playbook/12-checklist.md#rm-34) |
| "Write a README for my library" | What is the smallest working example? | [07 libraries](../experts/readme/by-kind/07-libraries.md) | [RM-33](../experts/readme/playbook/12-checklist.md#rm-33) |
| "Which badges?" | Which question does each answer? | [03 GFM](../experts/readme/foundations/03-gfm-techniques.md) · [Shields.io entry](../experts/readme/gallery/shields-io.md) | [RM-04](../experts/readme/playbook/12-checklist.md#rm-04) |
| "Alert or details block not rendering" | Blank lines, nesting, count? | [03 GFM](../experts/readme/foundations/03-gfm-techniques.md) | [RM-25](../experts/readme/playbook/12-checklist.md#rm-25) |
| "Sound less like marketing" | Which adjectives can be deleted or replaced by a number? | [04 tone and copy](../experts/readme/foundations/04-tone-and-copy.md) | [RM-28](../experts/readme/playbook/12-checklist.md#rm-28) |
| "Project is no longer maintained" | Where does the status go and what does it say? | [10 keeping it true](../experts/readme/cross-cutting/10-keeping-it-true.md) · [Pearcleaner entry](../experts/readme/gallery/pearcleaner.md) | [RM-30](../experts/readme/playbook/12-checklist.md#rm-30) |

## Hero style by product

| Product | Hero | Precedent |
|---|---|---|
| Menu bar monitor with several widgets | Composite of strip and popups | [Stats](../experts/readme/gallery/exelban-stats.md) |
| Menu bar manager with a concept to explain | Annotated screenshot | [Ice](../experts/readme/gallery/ice.md) |
| Small interaction (click, reveal) | Tiny GIF, under about 1 MB | [Hidden Bar](../experts/readme/gallery/hidden-bar.md) |
| Settings-driven utility | Settings window with glyphs | [Rectangle](../experts/readme/gallery/rectangle.md) |
| Terminal tool | Recording or per-feature image | [bat](../experts/readme/gallery/bat.md), [lazygit](../experts/readme/gallery/lazygit.md) |
| Library with a chart claim | Captioned light and dark chart | [uv](../experts/readme/gallery/uv.md) |
| Framework with a docs site | Banner and links only | [shadcn/ui](../experts/readme/gallery/shadcn-ui.md), [Zed](../experts/readme/gallery/zed.md) |

## Length target by kind

| Kind | Target | Counter-examples |
|---|---|---|
| Menu bar app | 100 to 200 lines, under about 1,800 words | [Rectangle](../experts/readme/gallery/rectangle.md) (3,100 words) |
| Windowed app | 150 to 250 lines | [LocalSend](../experts/readme/gallery/localsend.md) (335, with builds) |
| CLI | under about 400 lines, matrix collapsed or linked | [fzf](../experts/readme/gallery/fzf.md), [bat](../experts/readme/gallery/bat.md) |
| Library or framework | first example on screen one, rest linked | [Bubble Tea](../experts/readme/gallery/bubbletea.md) |
| Signpost | under 60 lines | [Zed](../experts/readme/gallery/zed.md), [shadcn/ui](../experts/readme/gallery/shadcn-ui.md) |

For a complete audit use the [checklist](../experts/readme/playbook/12-checklist.md); for a source index see the [resource index](../experts/readme/resource-index.md).
