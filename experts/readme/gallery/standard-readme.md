# Standard Readme specification

> **Category** · Gallery | **Kind** · meta: spec | **Studied** · 2026-12-06

**Source** · https://raw.githubusercontent.com/RichardLitt/standard-readme/HEAD/spec.md · fetched 2026-12-06
**Length** · spec of about 240 lines

## Above the fold

Spec file with required and optional sections.

## Outline

Title (required) > Banner > Badges > Short description (required, under 120 chars) > Long description > Table of contents (required over 100 lines) > Security > Background > Install > Usage > Extra sections > API > Maintainers > Thanks > Contributing > License (required)

## Strengths

- Gives a testable rule: short description under 120 characters and equal to the package description.
- The contents list is required only for READMEs over 100 lines.
- It fixes a section order that tools can lint.

## Tricks worth stealing

- Make the short description identical in README, package metadata and GitHub description.

## Weaknesses

- Aimed at libraries: install and usage come late, nothing for apps, screenshots, permissions or FAQ.

[Gallery index](00-index.md)
