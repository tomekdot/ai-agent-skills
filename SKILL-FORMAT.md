# SKILL.md format (works with every agent)

This repo is loaded by several runtimes on the same machine (Hermes, OpenClaw,
OpenCode, Codex/Claude Code). They do not agree on optional fields, so the
shared SKILL.md stays on the portable core and each runtime adds its own extras
locally.

## Portable frontmatter (what every loader reads)

```yaml
---
name: my-skill-name
description: What it does and when to use it.
---
```

- `name` and `description` are the only fields required by any loader.
  Everything else is optional and is ignored by loaders that do not know it.
- `name`: lowercase, hyphens, no spaces, <= 64 characters. Must match the
  skill's folder name.
- `description`: one or two sentences. The first ~57 characters are what a
  loader shows in its skill index, so put the trigger/capability there, not a
  preamble. Do not repeat the skill name.
- Optional neutral fields (safe everywhere): `version` (semver), `author`,
  `license`, `platforms`.

## Agent-specific fields: namespaced metadata

Tags and other extras live under `metadata:` in a namespace named after the
runtime that reads it:

| Runtime | Namespace | Example |
|---|---|---|
| Hermes | `metadata.hermes` | `metadata: { hermes: { tags: [ui, openplanet] } }` |
| OpenClaw | `metadata.openclaw` | `metadata: { openclaw: { tags: [ui, openplanet] } } |
| OpenCode | - | ignores metadata entirely |
| Codex / Claude Code | - | ignores metadata entirely |

Rules:

1. **Never guess a namespace.** If a skill is shared, either omit `metadata`
   completely or include one entry per runtime that must see it, with the same
   content in each. A lone `hermes:` or `openclaw:` block is only correct in a
   copy made for that runtime.
2. Unknown namespaces are harmless: a loader ignores keys it does not know, so
   two namespaces can coexist in one file.
3. Tags are for catalog grouping only. Nothing breaks if they are missing, so
   do not block a skill on them.

## Layout

```
<category>/<skill-name>/
├── SKILL.md            # frontmatter + the guide itself
├── references/*.md     # deep material, loaded on demand
├── scripts/            # runnable helpers
└── templates/          # copy-paste starting points
```

- Reference files are linked from SKILL.md, never inlined into it.
- All paths in prose are relative to the skill root.
- English only, no machine-local paths.

## Body structure

```
# <Skill> Skill
1-3 sentence intro: what it does, what it does not.

## When to Use          - triggers, plus "Don't use for:" counter-triggers
## Golden rules         - the non-negotiables, numbered so they can be cited
## <topic sections>     - procedures, tables, code
## Reference index      - table: file -> when to load it
```

Keep SKILL.md itself short; move anything longer than a screen or two into
`references/`.
