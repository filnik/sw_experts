# Shields.io

> **Category** · Gallery | **Kind** · meta: badges | **Studied** · 2026-12-06

**Source** · https://shields.io/ · fetched 2026-12-06
**Length** · service docs and repository README

## Above the fold

Badge service with static, dynamic and endpoint badges.

## Outline

Static badge format (label-message-color) > dynamic badges per service > endpoint badges from a JSON file > badge-maker library

## Strengths

- Static badge URLs are `img.shields.io/badge/label-message-color`.
- An endpoint badge reads a JSON file you host, as Zed does.
- Style options (flat, for-the-badge) change the look.

## Tricks worth stealing

- Use endpoint badges when no service exposes the number.

## Weaknesses

- Every badge is a request to a third party and a thing that can break.

[Gallery index](00-index.md)
