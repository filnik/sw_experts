# Writing or rewriting a README, step by step

> **Category** · Playbook | **Stack** · Any GitHub project, with depth for macOS apps | **Lifetime** · Repository to merged README

## Profile

Every run delivers three things, not only the README: the README, a `docs/` folder with an index, a user guide and the developer docs, and a full `docs/FAQ.md`. When `docs/` or the FAQ already exist, the run reviews and updates them instead of creating them, so the three stay consistent. The owner (6/12): docs and FAQ always, when they are not there yet.

The procedure turns the studied patterns into seven steps: gather facts from the repository and the shipped build, decide the shape, draft from a skeleton, make the visuals, move depth out, verify on a clean machine, and report. It is written for a rewrite of an existing README; for a new project skip the "read the current README" parts. The pass/fail list is the [checklist](12-checklist.md) and the macOS menu bar skeleton is the [template](13-template-macos-menubar.md).

## Patterns

**Bad ❌** Start by writing prose from memory, paste the old sections under new headings, add badges.

**Good ✅** Start from facts the repository can prove, choose the shape, then write only what the facts support. Every sentence about install, permissions, requirements or network use points to a file or a run.

## How to apply

### Step 1. Freeze the scope

Record the repository, branch and commit, the kind (menu bar app, windowed app, CLI, library), the intended reader (end user, developer, both) and whether the owner has a reference README. If the owner names one ("like Stats"), read its [gallery entry](../gallery/exelban-stats.md) and say which of its traits you are copying: a composite hero, a short flat outline, a symptom-titled FAQ, a stable-anchor contract with issue forms.

### Step 2. Gather inputs

Collect these; mark each FOUND, ASSUMED or MISSING with its source.

| Input | Where to look |
|---|---|
| Name, bundle id, one-sentence description | App target, `Info.plist`, repository description, package metadata |
| Platform, minimum OS, architectures | Deployment target in the project, `LSMinimumSystemVersion`, build settings |
| What it does, the five to ten real capabilities | Settings screens, menu items, source module list, current README |
| Hero material | Existing screenshots, a running build, the website, Figma or Keynote files |
| Distribution | Release assets and their names, Homebrew cask, App Store listing, website downloads, Sparkle feed |
| Signing state | `codesign -dv --verbose=4`, `spctl -a -vv`, `xcrun stapler validate` on the shipped build |
| Permissions | Usage description strings in `Info.plist`, entitlements, any TCC prompt seen on first run |
| Helpers and daemons | `SMAppService` or `SMJobBless` use, `Contents/Library/LaunchServices`, login items, system extensions |
| Network and data | URLs in the source, update checks, analytics SDKs, files and databases written |
| Uninstall footprint | `~/Library` entries created, helper paths, launch agents |
| Top repeated questions | Closed issues, discussions, support emails: pick the five most repeated |
| Support and funding | Issue templates, discussions, `FUNDING.yml`, website |
| Languages | `Localizable` files, translation platform |
| License, contribution policy | `LICENSE`, `CONTRIBUTING.md`, existing wording |
| Impostors | Search for lookalike download sites if the app is popular |

Do not invent. If a permission or host cannot be found, list it as OPEN and ask the owner.

### Step 3. Decide the shape

Decide and write each decision down in one line.

1. **Kind and skeleton.** Pick from the [skeletons](#skeletons).
2. **Hero style.** Composite, annotated screenshot, short GIF or generated image, from the [visuals guide](../foundations/02-visuals.md). Menu bar apps: show the menu bar.
3. **Badges.** At most five, or none. Name each and the question it answers.
4. **Install channels.** Permalink, cask, App Store. Mark any channel with a caveat.
5. **Sections that move out.** Use the [move-out table](../cross-cutting/08-what-to-move-out.md). Name the destination file for each.
6. **FAQ list.** The top five symptoms, with their issue links.
7. **Translations.** Default: English README and a supported languages list ([guide](../cross-cutting/09-translations.md)).
8. **Anchors to keep.** Search `.github/`, docs and the website for README anchors.

### Step 4. Draft

Fill the skeleton in this order: install, requirements, FAQ, features, then the tagline last. Apply the [tone rules](../foundations/04-tone-and-copy.md): imperative steps, exact UI labels, no hype words, no emoji headings. Write each permission and helper statement from the evidence in step 2.

### Step 5. Visuals

Produce or request the hero at 1600 to 1920 px wide, under about 1 MB, with a descriptive alt text; add a dark variant only if it needs one. Put files in `docs/img/` or on the project's own CDN. If the owner has no screenshots, list the shots needed (menu bar strip in two themes, each popup or window) and mark the hero as a placeholder with an HTML comment that CI or the owner can search for.

### Step 6. Move the depth out, and write the docs and the FAQ

Create or update each destination file with the content moved, leave a one-line pointer in the README, and keep an anchor alive only if something links to it.

Then, always, unless they already exist (then review and update them):

1. **`docs/README.md`, the index.** Two parts: the user guide and the developer docs (building, contributing, architecture, release, logs, protocol or API: what the moved sections became). One line per page.
2. **The user guide, `docs/guide/`.** One page per area a user meets, in the tone rules and with the exact UI labels:
   - app: each screen, window or tab, each settings group with every control and its default, each background behaviour (notifications, updates, helpers and services, what happens when they stop), first launch and uninstall;
   - CLI: install, first run, one page per command or group, configuration, shell integration;
   - library: getting started, one page per main concept or task, and a pointer to the API reference.

   Every capability the README lists has a guide page or section. Screenshots where they help, made by the same script as the README's.
3. **`docs/FAQ.md`, the full FAQ.** Every entry titled by the symptom in the user's words, the cause in one sentence, then a bold **Solution:** with the exact steps and Settings path. Sources: repeated issues, the error states and messages the code can show, permissions and helpers, install and uninstall, updates, where settings live and whether they survive updates, privacy and network, platform limits. The README keeps the four to six most common entries and links to the rest; an entry in both says the same thing.

Every behaviour, default and path in the guide and the FAQ comes from the code or a run, like the README's; what cannot be proven is listed as OPEN.

### Step 7. Verify and report

Run the [checklist](12-checklist.md) for the kind. Render the draft on github.com in light and dark and at a narrow width. Run the link checker. Install from the README on a clean account or VM and follow the uninstall. Run the checks on the docs and the FAQ too (RM-35, RM-36). Then report: what changed and why, the facts used with their sources, the files moved, open questions for the owner, and the checklist result using the [report template](12-checklist.md#report-template). Do not commit unless the owner asks.

<a id="skeletons"></a>

## Skeletons

Each skeleton lists H2 sections in order. Include a section only if the evidence exists.

**macOS menu bar app** (full text in the [template](13-template-macos-menubar.md))
`# Name` · icon · hero · one sentence · Installation (DMG permalink, cask, uninstall pointer) · Requirements · Features · First steps · FAQs (symptom titled) · Privacy or External API · Supported languages · Contributing and support · License.

**macOS windowed app or utility**
`# Name` · icon · hero · one sentence · Installation · Requirements · Features · Permissions (if more than two) · Usage (shortcuts table) · FAQs · Uninstall · Contributing · License. Developer notes go to `BUILDING.md`.

**Desktop app, cross-platform**
`# Name` · logo · hero · one sentence · Download (platform table with channels) · Compatibility table (minimum version and last supported) · Setup (firewall ports, portable mode) · How it works (two paragraphs) · Troubleshooting · Contributing · License. Model: [LocalSend](../gallery/localsend.md), minus the build guide.

**CLI**
`# name` · logo or recording · one sentence defining the tool by its defaults · Installation (one-liner, rest collapsed) · Quick start (first command) · Examples or integrations · Documentation links · Comparison or when not to use · Contributing · License. Guide: [CLIs](../by-kind/06-clis.md).

**Library or framework**
`# name` · logo or demo · one sentence with the design stance · Install (one line) · Smallest working example · Features with links · Compatibility table · Documentation · Community and support (Best for) · Contributing · License. Guide: [libraries](../by-kind/07-libraries.md).

**Signpost README** (large product with a docs site)
`# name` · badges (two) · one sentence · Installation (link to docs) · Developing (links) · Contributing · License · Sponsorship. Model: [Zed](../gallery/zed.md), [shadcn/ui](../gallery/shadcn-ui.md). Use only when the docs site is complete.

## Detection

Failures of the procedure itself: a README whose permissions section was written without reading the entitlements; a minimum macOS copied from the old README; install commands not run; a hero that is a placeholder at merge time; moved sections with no pointer.

## Resources

- [Checklist](12-checklist.md) · [template](13-template-macos-menubar.md) · [anatomy](../foundations/01-anatomy.md) · [gallery index](../gallery/00-index.md)

## Playbook checks

[RM-01](12-checklist.md#rm-01) to [RM-36](12-checklist.md#rm-36), chosen per kind; RM-35 and RM-36 (docs and FAQ) for every kind.
