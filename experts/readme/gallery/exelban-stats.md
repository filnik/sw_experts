# Stats (exelban/stats), the reference README

> **Category** · Gallery | **Kind** · macOS menu bar app | **Studied** · 2026-12-06 | **Depth** · deepest entry

**Source** · https://raw.githubusercontent.com/exelban/stats/HEAD/README.md · repository https://github.com/exelban/stats · issue form config https://raw.githubusercontent.com/exelban/stats/HEAD/.github/ISSUE_TEMPLATE/config.yml · fetched 2026-12-06 (repository at release v3.1.3, README last changed 2026-11-22)
**Length** · 163 lines, about 1,500 words, no table of contents, no badges, no alerts, no `<details>`.

## Above the fold

Four elements, in this order, with no badge row:

1. `# Stats`, a plain H1.
2. The app icon: a 256 px PNG shown at 120 px, centered with `<p align="center">`, wrapped in a link to the releases page.
3. Two full-width images, each a link to the releases page. **menus.png** is 1920x81: a strip of the menu bar in light, dark and coloured variants showing different widget styles (bars, sparklines, pie, text, battery). **popups.png** is 1920x944: the popups of every module (CPU, GPU, RAM, Disk, Network, Battery, Sensors, Bluetooth, Clock, combined) laid side by side on one colourful wallpaper, so the whole app is visible in one image.
4. One sentence: "macOS system monitor in your menu bar". It is also the GitHub repository description.

Both images live on the project's own CDN (`cdn.mac-stats.com`), not in the repository, so the images can be replaced without a commit. The markdown references no version, so images can be swapped by replacing the CDN files (the 2026-09-10 commit "replaced preview images with the new ones" is in the README history).

## Outline

Installation (Manual DMG, Homebrew, Headless over SSH, Uninstall, Legacy version) > Requirements > Features (ten bullets) > FAQs (eleven entries) > Open source, but not open contribution > Supported languages (37 names, most with translator credits) > License.

The order puts what a visitor needs to do first (get it, check it runs on their Mac) before what it does. The feature list is deliberately plain: one noun per line, no adjectives.

## How each concern is handled

| Concern | Treatment |
|---|---|
| Install | Manual DMG with a permalink (`releases/latest/download/Stats.dmg`, which works because the release carries exactly one asset with a fixed name), then `brew install stats`, then an SSH one-liner for headless use. |
| Gatekeeper | No section at all. The app is notarized, so there is nothing to explain. Silence is correct here. |
| Permissions | Handled as FAQs tied to a symptom, not as a setup chapter: Location Services (Wi-Fi name shows Unknown), System Settings > Menu Bar toggle on macOS 26 (icons missing), the macOS widgets switch. Each has a bold **Solution:** line with the exact Settings path. |
| Privileged helper | The uninstall section says the bundled script needs administrator rights to remove the SMC helper. The helper is mentioned only where it matters. |
| Uninstall | One command, `sh /Applications/Stats.app/Contents/Resources/Scripts/uninstall.sh`, shipped inside the app. |
| Requirements | Two lines: macOS 12 and newer, stable releases only (betas unsupported). A legacy-version link covers older Macs. |
| Privacy | A short External API entry: no telemetry or analytics, and a list of the three hosts the app contacts and for what, with a note that a firewall can block them. |
| Support and donation | Sponsorship text was removed from the README on 2026-02-25; funding lives in `.github/FUNDING.yml` (GitHub, Patreon, Ko-fi, PayPal), so GitHub shows the Sponsor button. The README says the best help is bug reports, translations and ideas. |
| Contribution | A candid section: open source, not open contribution; one maintainer; unsolicited pull requests may be closed; translations always welcome. |
| Translations | A single list of language names with translator credits and one closing sentence inviting more. The README itself is not translated. |
| Pushed out | No docs/ folder, no CONTRIBUTING or CHANGELOG file at the root. The README does not mention release notes; the repository has no CHANGELOG file, so releases and the website carry them. |

## Why it works

- **The picture is the product.** One wide image shows every module, so the visitor knows in two seconds whether this is what they want. It is a composite of real UI on a colourful background, not a framed screenshot of one window.
- **The FAQ is the support desk.** The README history shows entries being added in response to issues (2026-04-13 menu bar icons on macOS 26, 2026-05-27 desktop widgets, 2026-09-27 Wi-Fi location permission, 2026-07-17 uninstall and requirements). Each entry carries the answer plus a link to the discussion issue.
- **The README is wired into the issue process.** The issue form config has blank issues disabled and links to `#faqs`; the bug form has a required checkbox saying the reporter read the FAQ and searched closed issues; it links `#fan-control` and `#requirements`. So anchor names are a contract: renaming a heading breaks the issue form.
- **Honesty is cheap and specific.** Fan control is marked "not maintained" in the feature list and again in its own FAQ; the sensor FAQ explains that "efficiency core 1" is a thermal zone, not a core. Users stop filing the same bug.
- **Short and flat.** One level of headings, imperative install steps, bold **Solution:** lines.

## Tricks worth stealing

- Use a permalink to a fixed-name asset for the one download link.
- One composite hero (strip plus popups) hosted outside the repository.
- FAQ entries titled with the user's symptom, each ending in a bold Solution line and the issue link.
- A stable-anchor contract between the README and the issue forms; blank issues disabled.
- Funding through `.github/FUNDING.yml`, so the README carries no donation block.
- An External API list as the privacy statement.
- Uninstall script shipped inside the app bundle, documented in one line.
- An explicit open-source-not-open-contribution section to deflect unsolicited pull requests.

## Weaknesses

- The Features list is a list of nouns; it never says why this app over the built-in Activity Monitor or alternatives.
- No sentence on what a user will see after install (where to click, how to pick widgets); the images carry that.
- The language list has 37 entries and takes more lines than the install section.
- Requirements say macOS 12 while the SSH installer and legacy line add more cases; the Headless section is the most text-heavy part of the install.
- Images have alt text "Stats", which tells a screen reader nothing about the content.

[Gallery index](00-index.md)
