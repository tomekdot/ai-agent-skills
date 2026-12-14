---
name: github-bilingual-readme
description: "Create GitHub READMEs with an in-page PL/EN (or other) language switch. Covers the three real options — split README.<lang>.md (native language dropdown), <details> toggles, and anchor links — plus GitHub's no-JS constraint and Polish anchor-slug hygiene."
version: 1.0.0
author: tomekdot
license: MIT
platforms: [linux, macos, windows]
---

# GitHub Bilingual (Multilingual) README

Create a GitHub README that presents content in two or more languages with an in-page switch.

## When to use
- User asks for a language switch / toggle / "przycisk zmiany języka" on a GitHub README.
- A repo needs PL/EN (or other) docs but a single file is the default.

## Core constraint
GitHub renders README Markdown with **no JavaScript** and strips `<script>`, `<style>`, and `javascript:` hrefs. There is no real toggle button. Offer the user the three native options and let them pick — do not silently ship anchors and call it a "button."

## Options (ranked)

### 1. Split files → native GitHub language dropdown (RECOMMENDED for a true switch)
- `README.md` (English, GitHub default) + `README.pl.md` (Polish).
- GitHub auto-shows a language picker in the repo header when multiple `README.<lang>.md` exist (root or `docs/`).
- No config, no JS. This is the only way to get a genuine language switcher.
- Other langs: `README.pt.md`, `README.de.md`, etc. (2-char ISO 639-1, lowercase).

### 2. `<details>` toggle (single file, expand/collapse)
- Wrap each language section in `<details><summary>PL ...</summary> ... </details>`.
- One file, click to expand. Good when split files are undesired.
- Downside: content hidden until expanded; weaker for quick scanning / SEO.

### 3. Anchor links (scroll only, NOT a toggle)
- Top bar: `<a href="#pl-wersja-polska">PL</a> · <a href="#en-english-version">EN</a>` then `<a id="pl-wersja-polska"></a>` sections.
- Simple, but it only scrolls — it does NOT hide/show. Acceptable only if the user explicitly accepts a scroll-only link.

## Pitfalls
- `<script>` / `<style>` / `javascript:` are sanitized away — never rely on them.
- Frontmatter `lang:` at repo root affects GitHub Pages/Jekyll only, NOT the repo file view.
- Anchor IDs with Polish diacritics (`ąśćźż`) normalize inconsistently across browsers — use kebab-case ASCII slugs (`o-projekcie-pl`, `key-features-en`) for both `href` and `id`.
- Don't claim anchors are a "button" — set expectations with the user.

## Verification
- Split files: confirm file named exactly `README.<lang>.md`; both render on GitHub.
- `<details>`/anchors: open the rendered README and click — confirm expand/scroll works and deep links resolve.

See `references/github-i18n-patterns.md` for the option comparison table and Polish anchor conventions. A copy-paste starter with the anchor bar is at `templates/README-multi.md`.
