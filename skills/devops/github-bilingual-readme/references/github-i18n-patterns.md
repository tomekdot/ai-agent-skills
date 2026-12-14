# GitHub i18n Patterns — Reference

## What works (comparison)

| Pattern | True toggle? | Single file? | Native? | Notes |
|---------|--------------|--------------|---------|-------|
| `README.md` + `README.pl.md` | ✅ dropdown | ❌ (2 files) | ✅ GitHub | Only real language switcher |
| `<details>` blocks | ⚠️ expand/collapse | ✅ | ✅ GitHub | Content hidden until clicked |
| `<a href="#pl">` anchors | ❌ scroll only | ✅ | ✅ GitHub | Not a toggle |

## What does NOT work on GitHub
- `<script>` tags (stripped)
- `<style>` / CSS show-hide (stripped)
- `javascript:` URLs
- Frontmatter `lang:` at repo root (Jekyll/GitHub Pages only)
- Anything requiring client-side execution

## Polish anchor ID convention
Use ASCII kebab-case slugs to avoid diacritic normalization bugs:
- Good: `<a id="o-projekcie-pl"></a>`, `<a id="key-features-en"></a>`
- Link: `[PL](#o-projekcie-pl)`
- Avoid `ąśćźż` inside `id`/`href` — GitHub normalizes them inconsistently across browsers.

## Session note
User asked (PL, informal): "czy da sie zrób w jezyku polsksim w admeiekiej readme zeb na githubuei mozna bylo przyciksiem zmaniac" → wants a PL README with a button to switch language. Delivered anchors first (scroll-only), then explained the 3 real options and offered split-file dropdown as the genuine switch. See `templates/README-multi.md` for a copy-paste starter.
