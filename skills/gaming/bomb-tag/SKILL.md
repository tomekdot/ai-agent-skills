---
name: bomb-tag
description: "Bomb Tag / Zone Arena for ManiaPlanet 4 and TrackMania 2020: legacy Manialink HUD, zone triggers, Cloudflare Worker + D1, tests and deploy."
version: 1.0.0
author: tomekdot
license: MIT
---

# Bomb Tag / Zone Arena

Server-authoritative "hot potato" arena mode for ManiaPlanet 4 and TrackMania 2020.
It uses MediaTracker Manialink pages (HUD + silent zone triggers), a Cloudflare
Worker and D1. There is no custom game mode and no Openplanet plugin.

- Production Worker: `https://bomb-tag.tomekdot.workers.dev`
- D1 database: `bomb-tag-db` (separate resource, survives Worker redeploys)
- Project: the `bomb-tag` git repository; run commands from its root.
- User-facing docs in that repo: `README.md` (overview) and `INSTRUCTION.md`
  (full Polish setup, testing and troubleshooting guide).

## When to Use

- Changing Bomb Tag game rules, scoring, phases, fuse or scout logic.
- Editing the Worker routes, D1 schema, optimistic concurrency or auth.
- Editing the Manialink HUD, zone trigger pages or MediaTracker setup.
- Running unit tests, the live smoke test, deployment or D1 cleanup.
- Answering how the mode works, how to configure it or whether it survives.

Don't use for:

- Generic Openplanet AngelScript plugins (use `openplanet-plugin-dev`).
- Other Map/quest projects such as `flare-hunt` (use that repo's docs).
- TrackMania map generation (use `tm-mapgen`).

## Golden rules

1. **Worker + Manialink + D1 only.** Every player needs it to work natively in
   the game; no Openplanet plugin dependency and no custom ManiaScript mode.
2. **Legacy Manialink syntax only** in `/ml/hud.xml` and `/ml/zone`: `posn`,
   `sizen`, colours as `RRGGBBAA`. The MediaTracker Manialink block does not
   parse the v3 syntax (`pos`, `size`, `z-index`).
3. **ASCII only** in every Manialink response and template. Transliterate or
   strip non-ASCII display names through `src/format.js`; never emit non-ASCII
   bytes in `/ml/*`.
4. **Never put `--` inside an XML comment.** The ManiaScript lives inside
   `<script><!-- ... --></script>`, so even a string literal like `"--"` in
   the script breaks XML parsing (browsers show "Double hyphen within
   comment"; the game rejects the page). Write `("-" ^ "-")` instead.
   `test/logic.test.mjs` guards every rendered template comment.
5. **Game-specific user lookup is mandatory.**
   - ManiaPlanet 4 uses `LocalUser.Login` / `LocalUser.Name` (with Null guard)
     and the URL must NOT contain `game=tm2020`.
   - TrackMania 2020 uses `UserMgr.MainUserWebServicesInfo.Login` /
     `DisplayName` and every URL (HUD + all zones) must contain `&game=tm2020`.
   - Wrong lookup logs `Invalid access to parameter ... LocalUser` or leaves
     the HUD stuck at "WAITING FOR PROFILE".
6. **Keep fixed-width formats in sync.** `/state?format=text` is exactly 102
   ASCII chars and `/board?format=text` is exactly 28 ASCII chars. If you
   change a field or offset, update `src/format.js`, the parsing block in
   `src/pages/panel.xml` and the format tests together.
7. **Claims and triggers are idempotent by design.** Do not "fix" a repeated
   trigger into fresh points. `players.last_scout_serial` gives one scout per
   bomb cycle; a repeated zone report returns `noop` or `miss`. Do not widen
   D1 scoring to non-atomic read-then-write; keep the `version` + `apply_id`
   optimistic guard and retry loop.
8. **Never remove or rename existing routes:** `/`, `/ml/hud.xml` (alias
   `/hud.xml`), `/ml/zone`, `/state`, `/zone`, `/board`, `/labels`, `/events`,
   `/reset`. Players may have old URLs pinned in maps; new features are
   additive.
9. **`RESET_TOKEN` is a secret.** It lives only as a Worker secret and in the
   untracked `.dev.vars` for local tests. Never commit, print or paste it into
   docs or logs. `/reset` and `/labels` writes return `403` without it; label
   reads and gameplay endpoints are public.
10. **Throttle claims per login, never per IP.** A LAN party shares one public
    address; a per-IP claim rejection would silently lose a legitimate zone
    entry. The in-memory presence throttle only damps D1 writes and is not a
    correctness guard.
11. **Keep production D1 clean.** Test on a throwaway arena (`smoke-xxxxxx` or
    `test1`), never `/reset` the live `arena=1` unless the user asks. The
    smoke test resets and clears its own arena; verify row counts after runs.
    Schema changes go through `schema.sql`; redeploys must not touch data.
12. **Bump the URL cache buster when editing Manialink output.** The game
    caches Manialinks by URL; append or increment `&v=N` in game to see a new
    HUD. `Cache-Control: no-store` does not override the in-game URL cache.

## Quick reference

### Routes

| Route | Purpose |
|---|---|
| `GET /` | Plain-text route index (sanity check) |
| `GET /ml/hud.xml?arena=1&zones=6` | Live HUD panel Manialink; add `&game=tm2020` on TM2020 |
| `GET /ml/zone?arena=1&id=3` | Silent zone-trigger Manialink; add `&game=tm2020` on TM2020 |
| `GET /state?arena=1&login=X&name=Y&zones=6` | JSON state and HUD poll; `&format=text` returns the 102-char line |
| `GET /zone?arena=1&id=3&login=X&name=Y` | Zone entry report from the trigger page |
| `GET /board?arena=1` | JSON leaderboard; `&login=X&format=text` returns the 28-char line |
| `GET /labels?arena=1` | Zone name map (JSON) |
| `GET /labels?arena=1&key=SECRET&set=1:Bridge,2:Tunnel` | Set zone names (max 16 ASCII chars each) |
| `GET /labels?arena=1&key=SECRET&clear=1` | Clear zone names |
| `GET /events?arena=1&limit=50` | Recent events: `start`, `defuse`, `scout`, `explode` |
| `GET /reset?arena=1&key=SECRET` | Clear arena state, players and events (labels stay) |

### `/zone` outcomes

`defused` (holder reached the target), `scout` (non-holder first touch this
cycle), `noop` (repeat scout or unknown player), `miss` (wrong zone / old
zone), `cooldown`, `idle` (unknown arena: start it via `/state` or HUD first),
`busy` (all optimistic retries lost a race; retry later safely).

### Defaults (override in `[vars]` in `wrangler.toml`)

Fuse `40s` multiplayer, `35s` solo, minimum `15s`, `-3s` per pass; cooldown
`3s`; active window `30s`; heartbeat `8s`; max zones `24`; defuse `+1`; scout
`+1`; combo at `3` consecutive defuses `+1`. Defaults and clamping ranges are
in `src/game.js` (`DEFAULTS`, `ENV_KEYS`).

## Common workflows

```powershell
# From the bomb-tag project root
npm test          # 16 unit tests: pure logic, formatting, templates, HUD parsing
npm run smoke     # 31 live checks on a throwaway arena; needs RESET_TOKEN in env or .dev.vars

wrangler deploy   # publish Worker code; does not touch D1 data
# Schema changes only:
wrangler d1 execute bomb-tag-db --remote --file=schema.sql -y
```

- Local dev: apply `schema.sql` with `--local`, run `wrangler dev`, then
  `$env:BASE_URL = "http://127.0.0.1:8787"; npm run smoke`.
- MediaTracker: HUD clip uses **Block without end ON** and belongs to the
  in-game clip group; each zone clip uses `/ml/zone?arena=1&id=N`, **Block
  without end OFF**, **Stop when leave trigger ON**, short clip and the zone
  trigger as Condition. Use the same `arena` on HUD and every zone.
- Before editing HUD layout, read `references/manialink-and-mediatracker.md`.
  Before changing scoring or routes, read `references/game-rules-and-state.md`
  and `references/worker-and-d1.md`. For verification and deploy/backup
  recipes, read `references/testing-and-deployment.md`.

## Reference index

| File | Load when |
|---|---|
| `references/game-rules-and-state.md` | Rules, scoring, phases, idempotency, config keys, concurrency design |
| `references/worker-and-d1.md` | Routes, response formats, D1 schema, auth, deploy, schema apply, backup, cleanup SQL |
| `references/manialink-and-mediatracker.md` | HUD/zone templates, legacy syntax, XML comment trap, offsets, polling, MediaTracker setup, troubleshooting |
| `references/testing-and-deployment.md` | Unit test inventory, smoke test, manual curl checks, local dev, production cleanliness, 2030 durability answer |
