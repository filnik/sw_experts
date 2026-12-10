# How do I audit a repository as an open source project?

> **Category** · Playbook | **Stack** · GitHub projects | **Lifetime** · Launch, each release, yearly | **Checked** · 2026-12-09

## Profile

The audit reads a repository and its GitHub settings, rates 52 items by project type and reports what is essential-missing, recommended-missing, weak, fine, or overkill to skip, with a one-line fix each. It is read-only: every `gh` call is a GET or a GraphQL query, and no file in the target is changed. Fixes happen only when the owner asks. The README, `docs/` and the FAQ go to readme-expert; security depth goes to security-expert.

## Rules

- **Heavy reading in an agent.** The script output, the workflow files and the gallery comparisons are long. Run the audit in a sub-agent (Explore or a general agent on Sonnet or Opus) and keep only its report in the main session.
- **Facts before judgement.** The script prints facts keyed by OS id; the judgement uses the [checklist](09-checklist.md) and the type rating. Quote the evidence, not the item title.
- **Not visible is OPEN.** Settings that need admin (secret scanning, Dependabot alerts) print "not visible" for other people's repos. List them as OPEN with the one click that settles them.
- **Do not change settings, ever, during the audit.** Another process may be changing them at the same moment; record the time you read.

## The procedure

1. **Resolve the target.** A local path, or `owner/name`. For a path, take `origin` from git. Use `GH_CONFIG_DIR` if the token for that owner lives in a non-default gh config.
2. **Run the collector once.**

~~~sh
GH_CONFIG_DIR=~/.config/gh-personal python3 -I ~/Documents/projects/sw_experts/experts/open-source/playbook/os-audit.py <path or owner/name>
~~~

It needs `python3`, `gh` authenticated, and network access to api.github.com, api.securityscorecards.dev and formulae.brew.sh. It prints sections Type hints, Files, Repository settings, CI and supply chain, Releases and distribution, Community, Presentation.
3. **Detect the type** from the hints, the absence factor line, the release assets and the README: solo app, library, CLI, large project ([proportion](../foundations/02-proportion-by-project-type.md)). State the type and the evidence in the first line of the report. When two fit, use the stricter rating per item.
4. **Read what the script cannot judge.** The SECURITY.md text (scope, response time, channel), CONTRIBUTING (what it promises), the release runbook and the workflow files for release signing, `pull_request_target`, tokens and pinned actions, the README's privacy and install paragraphs. Look at the icon and the README images in light and dark: an original mark with no third-party logo (OS-50), the real UI with demo data only (OS-51). Read the tap's formula or cask: its form matches the release artefact, its `url` is a tag archive or release asset whose `sha256` matches, and a script another app loads lives in `libexec` with the link step in `caveats` (OS-39). Check the privacy and security claims against the code only if the owner asks; otherwise note them as unverified.
5. **Rate every item** PASS, WEAK, MISSING, OPEN or SKIP, with the file or API field as evidence. WEAK means present but failing its purpose (a SECURITY.md that links to a disabled advisory form; a Dependabot file with the wrong name; a template missing required keys).
6. **Bucket** using the type's rating from the checklist:
   - **Essential missing**: rating E and MISSING or WEAK-and-broken.
   - **Recommended missing**: rating R and MISSING.
   - **Present but weak**: any rating, present, not doing its job.
   - **Present and fine**: PASS (one short line, grouped).
   - **Overkill for this project (skip)**: rating O, whether present or missing; say why in four words.
7. **Write the report.** One line per item: `OS-NN · item · evidence · fix`. Order by severity then cost inside each bucket. Add an OPEN list for what only the owner can see. Keep it under about 60 lines.
8. **Offer to apply.** List the fixes that touch settings (name the exact command) and the fixes that touch files, and ask which. Delegate README, docs and FAQ work to `/readme-expert` and security depth to `/security-expert`. Apply nothing without an answer; commit nothing unless asked.
9. **After applying**, re-run the collector and show the before and after for the changed items.

## Report template

~~~markdown
Type: solo macOS app with a root daemon (absence factor 1; DMG notarized; Sparkle feed)
Read at: 2026-12-07 13:20 UTC; settings may have changed since.

Essential missing
- OS-NN · title · evidence · fix

Recommended missing
- ...

Present but weak
- ...

Present and fine
- OS-01, OS-02, ... (one line)

Overkill for this project (skip)
- OS-04 code of conduct: no Discussions, one maintainer

OPEN (owner to confirm)
- ...
~~~

## Patterns

**Bad ❌** "Add CODEOWNERS, a code of conduct, an SBOM and Scorecard" to a one-person app.

**Good ✅** "Essential missing: none. Recommended missing: topics and homepage (OS-15), pin actions to SHAs (OS-28). Skipped as overkill: 14 items, listed."

## Detection

Run a second time after fixes; the report should move items between buckets and nothing else.

## Sources

[Checklist](09-checklist.md), [proportion](../foundations/02-proportion-by-project-type.md), [worked example](10-worked-example-mac-fans.md).
