# Karabiner-Elements

> **Category** · Gallery | **Kind** · macOS app (keyboard remapper) | **Studied** · 2026-12-06

**Source** · https://raw.githubusercontent.com/pqrs-org/Karabiner-Elements/HEAD/README.md · repository https://github.com/pqrs-org/Karabiner-Elements · fetched 2026-12-06
**Length** · 150 lines, ~730 words

## Above the fold

Two badges (CI, public domain license) above the H1, then one sentence. No logo and no picture.

## Outline

Download (site, Homebrew) > Old releases > Supported systems > Usage (link) > Donations (link) > Localization (link) > rule > For developers (build steps)

## Strengths

- Supported systems is a nested list by macOS version with the Intel and Apple Silicon split.
- A horizontal rule separates what users need from what builders need.
- A developer note explains that permissions are tied to the signing identity, so a self-built copy needs them granted again, and how to reset.

## Tricks worth stealing

- Put a signing-identity warning where builders will see it.
- Link donations to a pricing page, not a button.

## Weaknesses

- Nothing visual for a product whose value is visual.
- Half of the file is build instructions for a few readers: belongs in BUILDING.md.

[Gallery index](00-index.md)
