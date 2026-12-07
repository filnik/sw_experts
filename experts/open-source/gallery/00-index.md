# Open-source project gallery

> **Category** · Gallery | **Checked** · 2026-12-07 | **Entries** · 18

One file per surveyed repository: what it has, what is missing or weak, one takeaway and the measured facts. Every fact was read from the GitHub API, the OpenSSF Scorecard API or Homebrew's formulae API on 2026-12-07 and will drift. The README of each repo is covered by the [README gallery](../../readme/gallery/00-index.md); this gallery looks at everything around it. The Maintainers column is my reading of the top-contributor share in the API, not a statement by the project.

| Entry | Kind | Maintainers | Stars | Scorecard |
|---|---|---|---|---|
| [exelban/stats](exelban-stats.md) | macOS menu bar app (system monitor with a fan module) | solo | 43,890 | 3.3 |
| [rxhanson/Rectangle](rectangle.md) | macOS app (window manager) | solo | 30,454 | 5.9 |
| [MonitorControl/MonitorControl](monitorcontrol.md) | macOS menu bar utility | small org | 34,950 | 4.4 |
| [lwouis/alt-tab-macos](alt-tab.md) | macOS app (window switcher) | solo | 16,627 | 3.5 |
| [jordanbaird/Ice](ice.md) | macOS menu bar manager | solo | 30,178 | n/a |
| [p0deje/Maccy](maccy.md) | macOS menu bar clipboard manager | solo | 22,611 | 4.5 |
| [sindresorhus/Plash](plash.md) | macOS app (website as wallpaper), Sindre Sorhus | solo | 4,043 | 1.4 |
| [sindresorhus/Gifski](gifski.md) | macOS app (video to GIF), Sindre Sorhus | solo | 8,621 | 2.3 |
| [hholtmann/smcFanControl](smcfancontrol.md) | macOS fan control for Intel Macs | solo, dormant | 2,518 | 2.4 |
| [nikitabobko/AeroSpace](aerospace.md) | macOS tiling window manager | solo | 24,072 | n/a |
| [BurntSushi/ripgrep](ripgrep.md) | CLI (search) | solo | 70,890 | 5.4 |
| [sharkdp/bat](bat.md) | CLI (cat clone) | small team | 61,870 | 5.4 |
| [cli/cli](github-cli.md) | CLI (GitHub's official) | company team | 47,564 | 7.4 |
| [Homebrew/brew](homebrew-brew.md) | CLI and package manager | large org | 50,532 | 6.9 |
| [curl/curl](curl.md) | CLI and library | large org, one lead | 43,842 | 7.9 |
| [microsoft/vscode](vscode.md) | desktop editor | company team | 195,754 | 7.4 |
| [kubernetes/kubernetes](kubernetes.md) | infrastructure platform | foundation | 128,965 | 7.6 |
| [pallets/flask](flask.md) | Python library (web framework) | small org | 74,770 | 7.1 |

The audited target, [filnik/mac-fans](../playbook/10-worked-example-mac-fans.md), is a worked example and not a gallery entry. A well-run closed-source fan tool was not surveyed; among open tools only Stats (sensors and fans) is current, and smcFanControl is a dormant counter-example.

## Cross-survey numbers

Counts below are over the 10 macOS apps, 3 CLIs, 4 large projects and 1 library. Detection is by file or API field, so an inherited account-level file counts where GitHub reports it.

| Practice | macOS apps (10) | CLIs (3) | Large (4) | Library (1) |
|---|---|---|---|---|
| Own or inherited CONTRIBUTING | 6 | 3 | 4 | 1 |
| Code of conduct | 4 | 1 | 4 | 1 |
| Security policy file or enabled | 1 | 2 | 4 | 1 |
| Private vulnerability reporting | 5 | 1 | 1 | 1 |
| CHANGELOG file | 1 | 2 | 3 | 1 |
| Issue forms (.yml) | 5 | 1 | 3 | 0 |
| CODEOWNERS or OWNERS | 0 | 1 | 4 | 0 |
| Dependabot or Renovate | 1 (misnamed file) | 2 | 3 | 0 |
| Any GitHub workflow | 5 | 3 | 3 | 1 |
| External actions pinned (90 percent or more) | 0 | 2 | 2 | 1 |
| Attestation step | 0 | 2 | 1 | 0 |
| Notarization step in a public workflow | 2 | 1 | 1 | 0 |
| Checksum asset on the latest release | 0 | 2 | 0 | 0 |
| Scorecard range | 1.4 to 5.9 | 5.4 to 7.4 | 6.9 to 7.9 | 7.1 |

Reading: the score follows process automation, not quality or popularity. Five macOS apps with large followings (Stats 3.3, Rectangle 5.9, MonitorControl 4.4, AltTab 3.5, Maccy 4.5) all score under 6.
