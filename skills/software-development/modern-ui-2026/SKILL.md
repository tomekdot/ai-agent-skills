---
name: modern-ui-2026
description: "Mandatory visual baseline for ANY web UI work: creating or editing templates, CSS, components, dashboards, forms or landing pages. Enforces a token-based CSS architecture, one icon set, modern 2026 layout patterns and a visual verification step. Use before writing UI in Django, HTMX, Alpine, plain HTML/CSS or any new project. Triggers on frontend work, templates, CSS, styling, dashboards, UI polish, responsive layout, design systems."
version: 1.0.0
---

# Modern UI 2026 — mandatory baseline

Load this skill BEFORE creating or editing any view, template, CSS or UI
component. Project-specific skills add their own rules on top; they do not
replace these. There is no exception for "small" UI changes.

## A. CSS architecture — zero raw framework look

1. Start from a token layer in `:root`, never from ad-hoc colours:
   - layered surfaces: `--bg-canvas`, `--bg-surface`, `--bg-elevated`
   - subtle borders: `--border-subtle`; depth via a 1px low-alpha top highlight
     (`inset 0 1px 0 rgba(255,255,255,.04)`), NOT thick grey `1px solid` boxes
   - ONE accent `--accent`; derive hover/disabled/soft states with `color-mix()`
   - radius scale `--radius-sm/md/lg` (12–16px for cards), consistent depth
   - spacing scale; `font-variant-numeric: tabular-nums` for times and counters
2. NO default framework colours in dark themes: Bootstrap blue switches, links,
   checkboxes, focus rings and badges must all be re-skinned with project tokens.
3. Button hierarchy: at most ONE primary per section. Everything else is a
   consistent ghost/subtle pill with equal height and alignment. No loud white
   or neon badges glued onto buttons.
4. ONE icon set per application (Bootstrap Icons `bi-*` OR Lucide). Never mix
   Font Awesome + Bootstrap Icons + emoji in headings, buttons or dates.
5. Compose from reusable classes (`.card-surface`, `.btn-primary`,
   `.btn-subtle`, `.chip`, `.switch-accent`). Do not hand-roll inline styles.

## B. Modern patterns (2026, no heavy bundler)

- Bento / layered cards with clear hierarchy, not flat boxes with empty halves.
- `@container` queries so components adapt to their container — critical when a
  side panel narrows the viewport.
- View Transitions on HTMX swaps: `hx-swap="innerHTML transition:true"`.
- `@starting-style` for rows entering a live list; no animation library needed.
- `backdrop-filter` / blurred ambient glow behind media cards (album art, cover)
  instead of a black void.
- Consistent focus/hover micro-interactions; every control has a visible focus
  ring in the accent colour.

## C. Anti-patterns — never ship these

- Placeholder text such as "Unknown Album", "N/A", or a wrong source label.
  Hide an optional field when empty instead of printing a placeholder.
- Icons glued to text (always `inline-flex` + `gap`).
- Uneven spacing, cramped rows or large empty areas in status/media cards.
- Browser-default `form-control`, `form-switch`, scrollbars or focus outlines.
- Duplicate rows or stale data presented as fresh (fix the data layer, not the
  label).

## D. Definition of done — visual verification is mandatory

After EVERY UI change:

1. Run the project's checks and tests.
2. Open the changed view in a browser at ~1400px AND at ~768px / split-screen.
3. Inspect a screenshot at both widths:
   - no clipped logo, no glued icon/text, no default blue controls,
     no empty card halves, no console errors;
   - action buttons share height/border style; long lists stay scannable.
4. Only then report completion. Describe what you verified, not what you hoped.

## Project overlays

- `aware-loc-django` owns app-specific conventions: 64px icon-only sidebar,
  compact listening-history list, bottom slide-up side panel, accent `#3ddc84`.
- This skill supplies the universal visual baseline those overlays build on.
