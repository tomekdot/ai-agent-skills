# Worker, routes and D1

Entry point: `src/index.js` (export default `{ fetch(request, env) }`).
Config: `wrangler.toml` with D1 binding `DB` -> database `bomb-tag-db` (EEUR)
and optional `[vars]`. `compatibility_date = "2026-12-15"`.

## Request handling

- `arena` query parameter is cleaned to `[A-Za-z0-9._-]`, max 16 chars,
  default `1`. Every table is keyed by arena, so arenas are fully independent.
  Tests use `smoke-xxxxxx` or `test1`; never test on the live arena `1`.
- `zones` is clamped 1..`maxZones` (24), default 6.
- `zoneId` in `/zone` and `/ml/zone` must be 1..`maxZones` or HTTP 400.
- Malformed login/zone gives plain-text 400. `/reset` and `/labels` writes
  without matching `key` give 403 `forbidden`.
- Content types: Manialink `text/xml; charset=utf-8`, fixed lines/fixed text
  `text/plain; charset=utf-8`, JSON `application/json; charset=utf-8`, all
  `cache-control: no-store, max-age=0`.
- `GET /ml/hud.xml` (and alias `/hud.xml`) accepts `arena`, `zones`, and
  `game=tm2020` (anything else uses the MP4 lookup). It renders
  `panelPage(url.origin, arena, zones, game)` so all in-page requests point
  back at the same origin.
- `GET /ml/zone` needs `id`; renders `zonePage(url.origin, arena, id, game)`.
- `GET /state`: `touchPresence`, `ensureArena`, then up to 6 attempts:
  load state+players, `settle`, apply transition if due and loop to re-read;
  otherwise build view, optionally join zone label, return JSON or the
  102-char text line. Unknown arena is created on first poll, which is why
  `/zone` before any `/state` returns `idle`.
- `GET /zone`: if arena row does not exist -> `idle`; else touch presence
  (forced, bypassing heartbeat throttle), retry up to 6 times applying a due
  timed transition first, then `applyZone`; returns plain status/outcome text.
  All retries lost -> `busy`.
- `GET /board`: JSON `{arena, rows:[{rank,login,name,points,defuses,
  explosions,streak,bestDefuseMs,active}]}`. `format=text` + `login` returns
  28-char line; `active` uses `activeWindowSec` cutoff.
- `GET /events`: newest first, `limit` clamped 1..100 default 50, selects
  `id, at, kind, login, zone, detail`.
- `GET /labels`: read without key; `set=1:Bridge,2:Tunnel` or `clear=1`
  require key. Labels are ASCII, max 16 chars, trimmed, stored only when
  non-empty. `/reset` does not delete zone labels.
- `GET /reset`: deletes players, events and arena row in one batch for that
  arena; returns `{arena, reset:true}`.

## D1 schema (`schema.sql`)

- `arenas` - one row per arena: `arena` PK, `version`, `apply_id`, `phase`
  (`idle|active|cooldown`), `serial`, `round_no`, `holder`, `holder_name`,
  `target_zone`, `zone_count`, `ends_at`, `fuse_total`, `next_round_at`,
  `passes`, `event_serial`, `event_kind`, `event_login`, `event_name`,
  `event_zone`, `event_points`, `updated_at`.
- `players` - PK `(arena, login)`: `name`, `points`, `defuses`, `explosions`,
  `streak`, `best_defuse_ms`, `last_scout_serial`, `last_seen`, `joined_at`.
- `events` - append-only log: `id` autoincrement, `arena`, `at`, `kind`,
  `login`, `zone`, `detail`; index `(arena, id)`.
- `zone_labels` - PK `(arena, zone)`, `label`.

`rowToState` / `rowToPlayer` map snake_case row columns to camelCase pure
objects and tolerate missing rows (idle arena defaults). Schema changes must
update `schema.sql` and be applied with:

```powershell
wrangler d1 execute bomb-tag-db --remote --file=schema.sql -y
```

## Optimistic concurrency in detail

`applyTransition(env, oldState, transition, now)` builds a D1 batch:

1. `UPDATE arenas SET version=<next>, apply_id=<uuid>, ... WHERE arena=?
   AND version=<old>`.
2. For each player update: `UPDATE players SET ... WHERE arena=? AND login=?
   AND EXISTS (SELECT 1 FROM arenas WHERE arena=? AND version=<next>
   AND apply_id=<uuid>)`.
3. If event: `INSERT INTO events ... SELECT ... WHERE EXISTS (...)` with the
   same version/apply_id predicate.

D1 `batch` is a transaction. If the arena `UPDATE` affected 1 row, all
guarded follow-ups see the new version/uuid and apply; otherwise none do and
the caller retries. Never split this into separate `.run()` calls. `version`
is incremented by `withEvent`/`idleTransition`/`startRound`/`scout`/`explode`/
`defuse`; `applyTransition` writes the transition's state version.

## Auth and secrets

- `RESET_TOKEN` must be set as a Worker secret (`wrangler secret put
  RESET_TOKEN`). Local tests read untracked `.dev.vars` (format
  `RESET_TOKEN=...`). Never commit or log the token.
- `checkSecret` requires both configured secret and exact `key` query match;
  missing secret fails closed (403).
- No auth on gameplay endpoints: anyone who knows the URL can poll `/state`
  or report `/zone` as a login. That matches the trusted map/event setting;
  do not add per-IP throttles to claims (a LAN party shares one IP).

## Worker commands

```powershell
wrangler deploy                    # code deploy only; D1 data untouched
wrangler tail                      # live logs if debugging a deploy
wrangler d1 execute bomb-tag-db --remote --json --command "SELECT ..."
wrangler d1 export bomb-tag-db --remote --output backup-bomb-tag.sql
```

Ensure no test rows remain after any manual/SQL experiment:

```powershell
wrangler d1 execute bomb-tag-db --remote --command "DELETE FROM events WHERE arena LIKE 'smoke-%'; DELETE FROM players WHERE arena LIKE 'smoke-%'; DELETE FROM zone_labels WHERE arena LIKE 'smoke-%'; DELETE FROM arenas WHERE arena LIKE 'smoke-%';" -y
wrangler d1 execute bomb-tag-db --remote --json --command "SELECT (SELECT COUNT(*) FROM arenas) AS arenas, (SELECT COUNT(*) FROM players) AS players, (SELECT COUNT(*) FROM events) AS events, (SELECT COUNT(*) FROM zone_labels) AS zone_labels;" 2>&1 | Select-String 'arenas|players|events|zone_labels'
```

Expected clean production state after tests: all four counts 0 (unless a real
event is active). Prefer `/reset?arena=smoke-...&key=...` and `/labels?arena=
smoke-...&key=...&clear=1` first; SQL is the fallback.
