# What belongs outside the README, and where does it go?

> **Category** · Cross-cutting | **Stack** · GitHub repositories | **Lifetime** · Whenever the README passes about 250 lines

## Profile

A README that carries everything stops being read. GitHub's own advice: a README should contain only what developers need to get started and contribute; longer documentation belongs in a wiki or other docs. [GitHub docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) The studied READMEs that are shortest and best-loved all use this split: [Zed](../gallery/zed.md) (48 lines), [shadcn/ui](../gallery/shadcn-ui.md) (17), [AltTab](../gallery/alt-tab.md) (7), [Hidden Bar](../gallery/hidden-bar.md) (97) and [Ice](../gallery/ice.md) (112).

| Content | Leave in the README when | Move to | Seen in |
|---|---|---|---|
| Build from source | Never, beyond one link | `BUILDING.md` or `docs/development/` | [Zed](../gallery/zed.md) (docs/src/development), [Hidden Bar](../gallery/hidden-bar.md) runbook |
| Contribution rules | Two lines and a link | `CONTRIBUTING.md` | [KeepingYouAwake](../gallery/keepingyouawake.md), [NetNewsWire](../gallery/netnewswire.md) |
| Release history | Never | GitHub Releases or `CHANGELOG.md` | [ripgrep](../gallery/ripgrep.md) links a changelog |
| Security policy | One line | `SECURITY.md` | [ripgrep](../gallery/ripgrep.md) has a vulnerability reporting section |
| Full user manual | Install, first steps, five common tasks | `docs/MANUAL.md` or a docs site | [Hidden Bar](../gallery/hidden-bar.md), [AeroSpace](../gallery/aerospace.md), [fzf](../gallery/fzf.md) (counter-example: manual inside) |
| Architecture | One paragraph and a link | `docs/ARCHITECTURE.md` | [Hidden Bar](../gallery/hidden-bar.md), [Tauri](../gallery/tauri.md) |
| Install matrix for 10+ systems | One or two lines | `docs/install.md`, `<details>` | [Starship](../gallery/starship.md) (details), [lazygit](../gallery/lazygit.md) (inline: heavy) |
| Config reference | Never past about ten options | docs site, man page | [zsh-autosuggestions](../gallery/zsh-autosuggestions.md), [Starship](../gallery/starship.md) |
| Known limits for a new OS | A link | `docs/<os>-known-limits.md` | [Hidden Bar](../gallery/hidden-bar.md) macOS 27 limits |
| Integrations and showcases | Never | `docs/integrations.md` | [Ollama](../gallery/ollama.md), [Bubble Tea](../gallery/bubbletea.md) (counter-examples) |
| Long FAQ | Top ten entries | website FAQ, discussions | [Gifski](../gallery/gifski.md) links a full FAQ |
| Contributor wall | Never | GitHub's contributors graph | [eul](../gallery/eul.md) (35 avatars: counter-example) |
| Sponsors and funding | One donate badge under the description and one line in the support section | `.github/FUNDING.yml` | [Ice](../gallery/ice.md) keeps a button; [Stats](../gallery/exelban-stats.md) removed its sponsor block |
| Code of conduct, issue forms | Never | `.github/` | [Stats](../gallery/exelban-stats.md) issue forms |
| Translations of the README | A switcher line | `README.<lang>.md` or `docs/` | [Translations](09-translations.md) |

## Patterns

**Bad ❌** A 260-line README with 100 lines of feature specification, 60 lines of build instructions and a plugin list.

**Good ✅** The README keeps the first-use path and links the rest by purpose.

~~~markdown
## Documentation
- [Manual](docs/MANUAL.md): every setting and troubleshooting.
- [Architecture](docs/ARCHITECTURE.md): how it works and known limits.
- [Building](BUILDING.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)
~~~

(Modelled on the Documentation section in [Hidden Bar](../gallery/hidden-bar.md).)

## Where GitHub looks

GitHub shows the README from `.github/`, then the repository root, then `docs/`, in that order. [GitHub docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) Special files are surfaced by name: `CONTRIBUTING.md` appears when someone opens an issue or pull request; `SECURITY.md` appears in the Security tab; `.github/FUNDING.yml` makes the Sponsor button ([Stats](../gallery/exelban-stats.md) uses it); issue forms in `.github/ISSUE_TEMPLATE/` can link back to README anchors ([Stats](../gallery/exelban-stats.md): `#faqs`). Keep the issue form and the README consistent: see [keeping it true](10-keeping-it-true.md).

## Decision rule

For each section, ask: does a first-time user need it to install or first-run? If yes, keep it. Does a returning user need it when something breaks? Keep the top few as FAQ, move the rest. Does only a contributor need it? Move it. Does it change every release (counts, changelog, version)? Move it or generate it.

Counter-evidence worth noting: [fzf](../gallery/fzf.md), [bat](../gallery/bat.md) and [lazygit](../gallery/lazygit.md) keep everything in one long file and are loved. They are CLIs whose users search a single page. For an app, prefer the split: [Rectangle](../gallery/rectangle.md) (3,100 words, feature specs inline) is more useful as a short README plus docs.

## How to check

### Static

Count the lines per section. Any section over about 40 lines that is not install or FAQ is a candidate to move. Find build or contributor material above the license. Search for hard-coded counts, versions and long lists.

### Dynamic

Check that every moved item is linked from the README, and that every link resolves on the default branch and on a release tag. Ask someone to find the build instructions starting from the README only.

## How to apply

Move one thing at a time, leave a one-line pointer in the README, and keep the old heading's anchor alive only if something links to it (issue forms, wiki, external posts). Use relative links so tags and forks keep working.

## Resources

- [GitHub docs: About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) · [community health files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions)
- [anatomy](../foundations/01-anatomy.md) · [macOS apps](../by-kind/05-macos-desktop-apps.md)

## Playbook checks

[RM-19](../playbook/12-checklist.md#rm-19) · [RM-22](../playbook/12-checklist.md#rm-22) · [RM-23](../playbook/12-checklist.md#rm-23)
