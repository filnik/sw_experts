# How should a project release, sign and distribute?

> **Category** · By area | **Stack** · GitHub Releases, macOS apps, CLIs, libraries | **Lifetime** · Every release | **Checked** · 2026-12-09

## Profile

Checks [OS-06](../playbook/09-checklist.md#os-06), [OS-07](../playbook/09-checklist.md#os-07), [OS-31](../playbook/09-checklist.md#os-31) to [OS-33](../playbook/09-checklist.md#os-33), [OS-36](../playbook/09-checklist.md#os-36) to [OS-41](../playbook/09-checklist.md#os-41) and [OS-52](../playbook/09-checklist.md#os-52). A release is the product most users meet. The surveyed solo macOS apps converge on one pattern: one asset with a fixed name (`Stats.dmg`, `Maccy.app.zip`, `AltTab-11.11.0.zip`), notes on the release, a cask in homebrew-cask with `auto_updates true`, and Sparkle doing the updating. Median gaps between the last ten releases range from 4 to 5 days (Ice, Brew, cli/cli) to 110 days (Flask).

## Rules

- **Version and notes every time.** A unique version identifier per release and human-readable notes (not a raw git log) are Best Practices requirements; notes should name fixed public vulnerabilities. 17 of the 18 surveyed latest releases have a non-empty body. Pick SemVer or CalVer, tag `vX.Y.Z`, say which in the changelog. Do not leave a dev build as the newest release (Ice) or one catch-all tag (Plash).
- **Changelog file.** Keep a Changelog layout: newest first, ISO dates, Added/Changed/Deprecated/Removed/Fixed/Security, an Unreleased section. A library should keep one; an app can point from the file to GitHub Releases.
- **macOS outside the App Store: sign, notarize, staple.** Developer ID signature with the hardened runtime and a secure timestamp, `xcrun notarytool submit --wait`, `xcrun stapler staple`, then `spctl --assess` to verify. Gatekeeper blocks or warns on software that is unsigned, not notarized or modified after signing. Note: Apple's page body could not be fetched on 2026-12-07; the steps are Apple's documented workflow and should be re-read at the source before quoting. [Apple Developer](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).
- **Homebrew enforces it.** The cask policy says casks must not require Gatekeeper to be disabled or bypassed, and the Homebrew 6.0.0 notes (2026-06-11) say casks failing Gatekeeper checks, deprecated in 5.0.0, remain on track to be disabled in September 2026. On 2026-12-07 the casks of Stats, Rectangle, MonitorControl, AltTab, Maccy, Ice and smcFanControl were neither deprecated nor disabled in the formulae API. Whether the cask policy sets a star threshold could not be read from the page; do not state one.
- **Package manager path.** The form follows the artefact: a cask (and a `.dmg`) for a `.app`, a formula for a CLI or a script, a registry for a library. For an app start with your own tap (`OWNER/homebrew-tap`, `Casks/NAME.rb`), run `brew style` and `brew audit --cask --strict --online`, mark `auto_updates true` for a Sparkle app, and update version and sha256 per release (mac-fans documents this in RELEASE.md). Submit to homebrew-cask when the app is notable and notarized. Libraries live in their registry; CLIs benefit from Homebrew core and the language registry.
- **A formula for a script another app loads.** Install into `libexec` and print the link into the host app's folder in `caveats`: Homebrew builds and post-install steps run in a sandbox that refuses writes outside it. Order matters: tag, then hash GitHub's tag tarball (the hash exists only after the tag), then push the formula, or the tap's CI and `brew livecheck` fail. Tell users to restart the host app after `brew upgrade` when it keeps the old code loaded. [Formula Cookbook](https://docs.brew.sh/Formula-Cookbook), [Acceptable Formulae](https://docs.brew.sh/Acceptable-Formulae), fetched 2026-12-09.
- **Checking a tap before it is public.** Seen with Homebrew 7.0.14 on 2026-12-09: `brew audit --strict --online` finds a formula only in a tapped tap, so `brew tap` it or link the working copy to `$(brew --repository)/Library/Taps/OWNER/homebrew-NAME` first; leave `HOMEBREW_NO_INSTALL_FROM_API` unset, or brew clones homebrew/core (about 1.5 GB); `brew style` installs actionlint and shellcheck as a side effect.
- **Update channel.** An app needs one. Sparkle with EdDSA signatures and a permanent feed URL that redirects to the release asset is the common choice. Back up the EdDSA key off the build machine and keep the feed domain renewed: every shipped copy asks that URL forever.
- **Checksums and signatures by type.** A CLI tarball needs checksums (ripgrep, cli/cli). A notarized, updater-signed app gets integrity from those; a hash in the release notes or the cask is enough. Detached GPG, cosign or minisign signatures (curl `.asc`) are recommended for libraries and CLIs, overkill for a notarized app.
- **Immutable and attested where you can.** See [CI and supply chain](05-ci-and-supply-chain.md).
- **Write the runbook.** A single page (RELEASE.md, `maintaining.md`) with prerequisites, the command, what it checks, where credentials live and how to roll back. Then turn it into a project skill, `.claude/skills/build-release/SKILL.md`, so an agent runs every step and checks what users get, and the maintainer keeps only commit, tag and push ([OS-52](../playbook/09-checklist.md#os-52)).

## Patterns

**Bad ❌** A release whose only asset is `App_v3_final(2).zip`, no notes, signed ad hoc, linked from a README that says "right-click, Open".

**Good ✅**

~~~text
v0.1.4  Fan-Monitor-0.1.4.dmg  appcast.xml
notes: what changed for users, grouped
signed Developer ID, hardened runtime, notarized, stapled; Sparkle EdDSA in the appcast
cask updated with version and sha256 after publishing
~~~

## Detection

`os-audit.py` section **Releases and distribution**: latest tag, date, assets, notes present, immutable flag, cadence, Homebrew entries and the owner's tap. Dynamic: install the published DMG on a clean account and run the update check.

## Sources

[S6](../resource-index.md#sources) [S13](../resource-index.md#sources) [S18](../resource-index.md#sources) [S19](../resource-index.md#sources) [S20](../resource-index.md#sources) [S21](../resource-index.md#sources) [S22](../resource-index.md#sources) [S25](../resource-index.md#sources) [S26](../resource-index.md#sources) [S31](../resource-index.md#sources); gallery: [Stats](../gallery/exelban-stats.md), [Rectangle](../gallery/rectangle.md), [AltTab](../gallery/alt-tab.md), [ripgrep](../gallery/ripgrep.md), [curl](../gallery/curl.md).
