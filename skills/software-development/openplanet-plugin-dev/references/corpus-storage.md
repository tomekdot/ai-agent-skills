# Corpus storage convention (where fetched plugins live)

A plugin-training corpus was fetched from openplanet.dev (109 plugins, cross-game:
Trackmania / Maniaplanet 4 / Turbo / Forever). Storage rule:

**Corpus → `Openplanet4/PluginCorpus/`, NOT in the git repo.**
The git repo (`Documents/Code/map-git-op/`) holds ONLY the `map-git` plugin. The
corpus is reference material for the model to study/compare against.

```
Openplanet4/PluginCorpus/
├── INDEX.md             ← plugin -> games -> .as count (read this first)
├── unpacked/<slug>/     ← AngelScript source (study here)
├── packed/<slug>.op     ← original ZIP archives
└── pages/<slug>.html    ← openplanet.dev description pages
```

The `.op` files were fetched via `https://openplanet.dev/plugin/<slug>/download`
(303 redirect to CDN). They unpack with `zipfile` to `info.toml` + `src/*.as`
(+ sometimes a native `.dll`).
