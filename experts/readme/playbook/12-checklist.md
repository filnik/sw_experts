# Static README checklist

> **Category** · Playbook | **Stack** · Any GitHub project | **Lifetime** · Draft to release

## Profile

A reviewer can establish by reading the README, the repository and one clean-machine install whether each item below passes. Each RM number identifies one obligation; use a suffix (RM-09.a) when several independent items fail the same check. Severity assumes a public project with ordinary visitors: High items stop someone installing or trust the project, Medium items cost time, Low items are polish.

## Patterns

**Bad ❌** A review that says the README looks nice.

**Good ✅** A review that lists the check ID, the line, the evidence and the smallest fix.

~~~markdown
**RM-09.a · High · README.md:42**
> Download the app and run it.
Scenario: the app needs Accessibility; without it the shortcuts do nothing and the README does not say so.
~~~

## Detection

### Static

Read the README on github.com in light and dark, run the commands below from the repository root, and read the project's Info.plist, entitlements and release assets for the macOS checks. Replace OWNER, REPO, ASSET and App with real values. A command that prints nothing is not proof: confirm in the rendered page.

### Dynamic

Install on a clean macOS user account or VM using only the README. Record every dialog, missing icon and unexplained step. Follow the uninstall steps. Those observations settle RM-06 to RM-12, RM-15 and RM-32 to RM-33.

## How to apply

1. **Pick the kind** (menu bar app, windowed app, CLI, library) and skip checks whose Applies column does not match.
2. **Run each check** and record PASS, FAIL, OPEN or N/A with the line or file as evidence. OPEN needs the missing information and the smallest way to get it.
3. **Rank** FAIL items by severity, then by cost. One finding per root cause.
4. **Fix in order:** High items, then the first screen (RM-01 to RM-05), then Medium, then Low.
5. **Re-run** the checklist on the rendered page after the edit.

### Checks

<a id="rm-01"></a>

#### RM-01 · Name and one-line pitch

**High** · All · [01-anatomy](../foundations/01-anatomy.md) · [04-tone-and-copy](../foundations/04-tone-and-copy.md)

The title matches the repository, package or app name, and one sentence says what it is, where it runs and for whom. The sentence matches the GitHub description and package metadata.

~~~sh
head -20 README.md
~~~

**Check.** Read the first screen. Compare the sentence with the repository description and the package or cask description. Count characters (aim under 120).

**Fix.** Rewrite as category plus platform plus one differentiator. Set the GitHub description to the same sentence.

<a id="rm-02"></a>

#### RM-02 · Hero shows the product in use

**High** · Apps, CLIs with a UI · [02-visuals](../foundations/02-visuals.md)

Within the first screen there is one image or GIF of the product doing its job. For a menu bar app it includes the menu bar itself. A logo on a gradient does not count.

~~~sh
rg -n '<img|!\[' README.md | head
~~~

**Check.** View the rendered page without scrolling. Ask what the product is from the image alone.

**Fix.** Compose a hero (menu bar strip plus popup, or an annotated screenshot) or record a GIF under 1 MB.

<a id="rm-03"></a>

#### RM-03 · Icon or logo handled correctly

**Medium** · Apps · [02-visuals](../foundations/02-visuals.md) · [03-gfm](../foundations/03-gfm-techniques.md)

An icon of 100 to 200 px is centered with an align attribute, has alt text and does not push the pitch below the fold. No `style=` attribute is used for layout.

~~~sh
rg -n 'style=' README.md
~~~

**Check.** Search for `style=` and check rendered size.

**Fix.** Use `<p align="center"><img width="120" alt="...">`.

<a id="rm-04"></a>

#### RM-04 · Badges are few and answer a question

**Low** · All · [03-gfm](../foundations/03-gfm-techniques.md) · [07-libraries](../by-kind/07-libraries.md)

At most five badges, each answering a visitor's question (version, platform and minimum OS, license, build). No duplicates (two download counters, two version badges) and no vanity or social badges above the install.

~~~sh
rg -c 'shields.io|badge' README.md
~~~

**Check.** Count badges. Open each URL and confirm it renders and is current.

**Fix.** Delete duplicates and decoration. Prefer dynamic badges to hard-coded ones.

<a id="rm-05"></a>

#### RM-05 · Install is reachable on the first screen or two

**High** · All · [01-anatomy](../foundations/01-anatomy.md) · [06-clis](../by-kind/06-clis.md)

The download link or install command appears within about 40 lines of the top and before any build, contributor or sponsor content.

~~~sh
rg -n -m3 'brew install|releases|Download|npm install|cargo install|go get|pip install' README.md
~~~

**Check.** Count lines from the top to the first install command or link.

**Fix.** Move sponsors, contents lists and history below install.

<a id="rm-06"></a>

#### RM-06 · Download link is a stable permalink, with a package-manager path

**High** · Apps · [05-macos](../by-kind/05-macos-desktop-apps.md)

The download points to `releases/latest/download/<fixed asset name>` or the Releases page, and a Homebrew cask command is given if a cask exists. The asset name in the latest release matches the link.

~~~sh
curl -sIL -o /dev/null -w '%{http_code}\n' https://github.com/OWNER/REPO/releases/latest/download/ASSET
~~~

**Check.** HEAD the permalink and confirm a redirect to the asset. Run the brew command on a clean machine.

**Fix.** Rename the release asset to a fixed name, or link the Releases page.

<a id="rm-07"></a>

#### RM-07 · Requirements stated, with older-OS path

**High** · Apps · [05-macos](../by-kind/05-macos-desktop-apps.md)

Minimum macOS (and architecture if relevant) is stated next to install and equals the deployment target. A line points to the last release for older systems. Beta OS support is stated.

~~~sh
rg -n 'MACOSX_DEPLOYMENT_TARGET|LSMinimumSystemVersion' .
~~~

**Check.** Compare with the deployment target in the Xcode project and with the shipped Info.plist.

**Fix.** Add or correct the line. Link the last release for each older range.

<a id="rm-08"></a>

#### RM-08 · Gatekeeper and notarization are handled by state

**Medium** · Apps · [05-macos](../by-kind/05-macos-desktop-apps.md)

If the build is Developer ID signed and notarized, no Gatekeeper text appears. If not, one alert says so, why, and the exact way to open it. If impostor sites exist, an alert names the official channels.

~~~sh
spctl -a -vv /Applications/App.app; xcrun stapler validate /Applications/App.app
~~~

**Check.** Run `spctl -a -vv App.app` and `xcrun stapler validate App.app` on the shipped build and compare with the README.

**Fix.** Add or remove the alert to match reality.

<a id="rm-09"></a>

#### RM-09 · Each permission is explained

**High** · Apps · [05-macos](../by-kind/05-macos-desktop-apps.md)

For each permission (Accessibility, Screen Recording, Location, Full Disk Access, Input Monitoring, notifications, login item): what it enables, where to grant it, what breaks if denied, and whether it is optional.

~~~sh
rg -n 'NS.*UsageDescription|com.apple.security' --glob '*.plist' --glob '*.entitlements' .
~~~

**Check.** List usage descriptions and entitlements, then find each in the README or FAQ.

**Fix.** Add a row per permission, or an FAQ entry with the Settings path and the reset command.

<a id="rm-10"></a>

#### RM-10 · Privileged helper and admin rights disclosed

**High** · Apps with helpers or daemons · [05-macos](../by-kind/05-macos-desktop-apps.md)

If the app installs a helper tool, daemon or kernel or system extension, the README says so, what it does, and that removing it needs admin rights.

~~~sh
rg -n 'SMJobBless|SMAppService|PrivilegedHelperTools|SystemExtension' .
~~~

**Check.** Look for SMJobBless, SMAppService, `Contents/Library/LaunchServices`, `PrivilegedHelperTools` and system extensions in the project and the built bundle.

**Fix.** Add one sentence under Requirements or Uninstall. Link the security review if one exists.

<a id="rm-11"></a>

#### RM-11 · Uninstall is complete

**Medium** · Apps · [05-macos](../by-kind/05-macos-desktop-apps.md)

Uninstall covers the app, preferences, login item, helper and caches, ideally as one command or a script shipped in the bundle.

**Check.** Follow the steps on a test account and list leftovers in `~/Library` and `/Library`.

**Fix.** Ship an uninstall script and document it in one line, as Stats does. Add the cask `--zap` note if a cask exists.

<a id="rm-12"></a>

#### RM-12 · Updates explained

**Low** · Apps · [05-macos](../by-kind/05-macos-desktop-apps.md)

One line says how the app updates (built-in, Homebrew, App Store) and any channel that does not update.

**Check.** Search for update text near install.

**Fix.** Add the line; add per-channel caveats.

<a id="rm-13"></a>

#### RM-13 · Features are concrete, short and true

**Medium** · All · [04-tone](../foundations/04-tone-and-copy.md)

At most about ten bullets, one line each, noun-first or capability-first, each checkable. Unmaintained or partial features are marked.

**Check.** Read each bullet: could it be false? Does any use hype words?

**Fix.** Rewrite to capabilities. Mark limits in place.

<a id="rm-14"></a>

#### RM-14 · Images are light, described and hosted well

**Medium** · All · [02-visuals](../foundations/02-visuals.md) · [10-keeping](../cross-cutting/10-keeping-it-true.md)

Each image has descriptive alt text, is under about 1 MB (GIF under about 1 MB), has an explicit width, works in light and dark, and is hosted in the repo or on infrastructure the project controls.

~~~sh
rg -n 'imgur|githubusercontent' README.md
~~~

**Check.** List images with size and host. View in dark mode.

**Fix.** Compress, add `width`, add alt text, use `<picture>` where needed, move off third-party hosts.

<a id="rm-15"></a>

#### RM-15 · First step after install is stated

**Medium** · Apps, CLIs · [04-tone](../foundations/04-tone-and-copy.md) · [06-clis](../by-kind/06-clis.md)

The reader learns what to do first: where the menu bar icon appears, which shortcut opens it, which command to run, which config file to create.

**Check.** Install following only the README and note whether the first action is obvious.

**Fix.** Add a short First steps or Usage section, or one sentence under install.

<a id="rm-16"></a>

#### RM-16 · FAQ is symptom-titled and driven by real issues

**High** · Apps · [05-macos](../by-kind/05-macos-desktop-apps.md) · [10-keeping](../cross-cutting/10-keeping-it-true.md)

Each FAQ entry is titled with the symptom in the user's words, gives the cause in a sentence, and ends with a bold **Solution:** with the exact steps. Entries come from repeated issues, not guesswork. OS-version-gated entries name the version.

**Check.** Compare the FAQ with the last 30 closed issues and the three most repeated questions.

**Fix.** Add entries for repeats; delete entries for fixed bugs.

<a id="rm-17"></a>

#### RM-17 · Privacy and network behaviour stated

**Medium** · Apps · [05-macos](../by-kind/05-macos-desktop-apps.md)

The README says whether the app collects telemetry, lists the hosts it contacts and why, and what is stored locally for apps that see clipboard, keyboard, screen or files.

~~~sh
rg -n 'https?://' --glob '*.swift' --glob '*.m' --glob '*.kt' . | head -40
~~~

**Check.** Search the source for URLs and network calls and compare with the README.

**Fix.** Add an External API or Privacy entry listing each host and purpose.

<a id="rm-18"></a>

#### RM-18 · Limits are stated plainly

**Medium** · All · [04-tone](../foundations/04-tone-and-copy.md)

What the product does not do, is not maintained, or will not be accepted is stated: unsupported hardware, legacy features, pull request policy.

**Check.** Check against the top closed-as-not-planned issues.

**Fix.** Add one sentence per recurring no.

<a id="rm-19"></a>

#### RM-19 · Support, contribution and funding paths are clear

**Medium** · All · [08-move-out](../cross-cutting/08-what-to-move-out.md)

The README says where to ask (issues, discussions), what issues must contain, and how contributions are handled. Funding is `.github/FUNDING.yml`, one donate badge under the description and one donate line in the support section; no sponsor banners or logos.

~~~sh
ls .github .github/ISSUE_TEMPLATE
~~~

**Check.** Check `.github/` and the README tail.

**Fix.** Add two lines, the FUNDING file, the donate badge and line; link CONTRIBUTING.

<a id="rm-20"></a>

#### RM-20 · License and asset rights stated

**Low** · All · [01-anatomy](../foundations/01-anatomy.md)

A license line links the LICENSE file. If the icon or name has different terms, say so.

**Check.** Check the end of the README and the LICENSE file.

**Fix.** Add the line.

<a id="rm-21"></a>

#### RM-21 · Translations handled deliberately

**Low** · Apps · [09-translations](../cross-cutting/09-translations.md)

Either an English README with a list of app languages and a translation platform link, or a switcher line to maintained translated files. No flag row. Translated files link back.

~~~sh
ls README*.md docs/README* 2>/dev/null
~~~

**Check.** List `README.*.md` and compare dates.

**Fix.** Remove stale translations or label them. Use the supported-languages list.

<a id="rm-22"></a>

#### RM-22 · Length matches the kind

**Medium** · All · [01-anatomy](../foundations/01-anatomy.md) · [08-move-out](../cross-cutting/08-what-to-move-out.md)

An app README stays near 100 to 200 lines and under about 1,800 words; a CLI stays under about 400 lines with the matrix collapsed or linked; a library shows install and a sample on the first screen. Reference material is linked.

~~~sh
wc -l -w README.md
~~~

**Check.** Run `wc -l -w README.md` and list sections over 40 lines.

**Fix.** Move long sections per the move-out table.

<a id="rm-23"></a>

#### RM-23 · Developer material is separated

**Medium** · All · [08-move-out](../cross-cutting/08-what-to-move-out.md)

Build, signing and release notes sit in `BUILDING.md` or `docs/`, or below a rule at the end. They never precede install.

~~~sh
rg -n -i '^#+ .*(build|developer|compil)' README.md
~~~

**Check.** Search for build and signing headings and check their position.

**Fix.** Move them and leave a link.

<a id="rm-24"></a>

#### RM-24 · Links and image paths are relative and stable

**Medium** · All · [03-gfm](../foundations/03-gfm-techniques.md) · [10-keeping](../cross-cutting/10-keeping-it-true.md)

Files in the repository are linked relatively; images do not depend on a host that can vanish; the Releases permalink replaces version-specific URLs.

~~~sh
rg -n 'github.com/OWNER/REPO/(blob|raw)' README.md
~~~

**Check.** Search for absolute github.com blob links to this repository and third-party image hosts.

**Fix.** Convert to relative links; re-host images.

<a id="rm-25"></a>

#### RM-25 · GitHub Markdown is correct

**Medium** · All · [03-gfm](../foundations/03-gfm-techniques.md)

At most two alerts, none stacked or nested; `<details>` has blank lines inside; no stripped HTML (`style`, `script`, `iframe`); headings that are linked from elsewhere keep their anchors; ATX headings.

~~~sh
rg -n '<script|<iframe|style=|\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]' README.md
~~~

**Check.** Render on github.com in light and dark. Search for the stripped constructs.

**Fix.** Fix per the rules in the GFM guide.

<a id="rm-26"></a>

#### RM-26 · All links resolve

**High** · All · [10-keeping](../cross-cutting/10-keeping-it-true.md)

Every link, badge URL and anchor resolves; the issue forms' README anchors exist.

~~~sh
lychee --no-progress README.md
~~~

**Check.** Run a link checker and click every in-page anchor.

**Fix.** Fix or remove. Add the checker to CI.

<a id="rm-27"></a>

#### RM-27 · No hard-coded numbers that go stale

**Medium** · All · [10-keeping](../cross-cutting/10-keeping-it-true.md)

Version numbers, download counts, star counts and dates are generated, badged or absent.

~~~sh
rg -n '[0-9]+\.[0-9]+\.[0-9]+|[0-9]+ (downloads|stars)' README.md
~~~

**Check.** Search for digits patterns in prose.

**Fix.** Replace with a badge or remove.

<a id="rm-28"></a>

#### RM-28 · Tone is plain and specific

**Medium** · All · [04-tone](../foundations/04-tone-and-copy.md)

No hype words, no emoji in headings, imperative steps, exact UI labels, numbers instead of adjectives, paragraphs under four lines.

~~~sh
rg -n -i 'blazing|revolutionary|seamless|powerful|effortless|next-gen|supercharge' README.md
~~~

**Check.** Search for hype words and emoji headings.

**Fix.** Delete or replace; see the tone guide.

<a id="rm-29"></a>

#### RM-29 · Accessible without images

**Medium** · All · [02-visuals](../foundations/02-visuals.md)

All install and requirement text is real text, not inside an image; every image has alt text; heading levels are sequential; colour contrast holds in both themes.

**Check.** Read the page with images off. Check alt text and heading order.

**Fix.** Move text out of images; add alt; fix the heading order.

<a id="rm-30"></a>

#### RM-30 · Project status is honest

**Low** · All · [10-keeping](../cross-cutting/10-keeping-it-true.md)

If the project is unmaintained, in beta or on hold, a single notice at the top says so and links the reason; it is removed when that stops being true.

**Check.** Compare the last release and commit dates with the claim.

**Fix.** Add or remove the notice.

<a id="rm-31"></a>

#### RM-31 · README anchors used elsewhere are protected

**Medium** · Projects with issue forms · [03-gfm](../foundations/03-gfm-techniques.md) · [10-keeping](../cross-cutting/10-keeping-it-true.md)

Anchors referenced from `.github/ISSUE_TEMPLATE/`, docs and the website still resolve after editing. Blank issues are disabled if the FAQ is meant to catch questions first.

~~~sh
rg -n '#[a-z0-9-]+' .github
~~~

**Check.** Search `.github` and docs for `README.md#` and `#faq`.

**Fix.** Restore the heading or update the links in the same change.

<a id="rm-32"></a>

#### RM-32 · CLI: install one-liner and first command work

**High** · CLIs · [06-clis](../by-kind/06-clis.md)

A copy-paste install line for the main platform and a first command whose output matches the README.

**Check.** Run both in a clean container.

**Fix.** Fix the commands or the screenshot.

<a id="rm-33"></a>

#### RM-33 · Library: smallest example is complete and runs

**High** · Libraries · [07-libraries](../by-kind/07-libraries.md)

Install command and a complete minimal example (imports, setup, call, output) work on the stated versions.

**Check.** Paste into an empty project and run.

**Fix.** Complete the sample; consider testing it in CI.

<a id="rm-34"></a>

#### RM-34 · Comparisons and benchmarks show their commands

**Medium** · CLIs, libraries · [06-clis](../by-kind/06-clis.md)

Every number in a comparison has the command, the machine and the condition; a caveat says one benchmark is not enough.

**Check.** Look for a number without a command.

**Fix.** Add the command column and the environment.

<a id="rm-35"></a>

#### RM-35 · A docs folder with an index and a user guide exists

**High** · All kinds · [11-procedure](11-procedure.md)

`docs/README.md` indexes a user guide and the developer docs. Every capability the README lists has a guide page or section, with exact UI labels and defaults; every section moved out of the README has its page.

**Check.** List the README's capabilities and moved sections, then find each in `docs/`.

**Fix.** Create the missing index, guide page or developer page from the code, as in step 6 of the procedure.

<a id="rm-36"></a>

#### RM-36 · A full FAQ exists and agrees with the README

**High** · All kinds · [11-procedure](11-procedure.md)

`docs/FAQ.md` holds symptom-titled entries with a bold **Solution:** each, covering the error states the code can show, install, uninstall, updates, settings persistence, privacy and platform limits. The README's FAQ is a subset that links to it, and shared entries say the same thing.

**Check.** Compare the README's FAQ with `docs/FAQ.md` entry by entry; list the error and warning strings in the code and find each symptom in the FAQ.

**Fix.** Add the missing entries; make the README's copies match.

### Report template

Copy the block, replacing every placeholder. Findings list FAIL only; PASS and OPEN go under Coverage.

~~~~markdown
## Findings

**RM-xx.a · Severity · path:line**
> Up to six short quoted lines from the README.
Scenario: who is affected and what they cannot do.

## Evidence

### RM-xx.a

Check · what was read or run and the result.
Fix · the smallest change, with the proposed text.

### Coverage

Scope · README path, commit, kind, build or release inspected, clean-machine run yes or no.
PASS / N/A · RM IDs with the evidence or reason.
OPEN · RM ID, missing information, smallest check.
~~~~

## Resources

- [Anatomy](../foundations/01-anatomy.md) · [procedure](11-procedure.md) · [template](13-template-macos-menubar.md) · [gallery](../gallery/00-index.md)
- [lychee](https://github.com/lycheeverse/lychee) for RM-26

