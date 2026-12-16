# Game rules and state machine

Pure logic lives in `src/game.js` (no D1, no HTTP) so every rule is
deterministic and unit-testable. `src/index.js` loads state from D1, calls
`settle`/`applyZone` and persists the returned transition.

## Arena cycle

One arena has one active bomb: one holder, one target zone, one fuse.

- **First join / wake-up**: `settle` starts a round when an idle arena has an
  active login. Phase becomes `active`, `serial` and `round_no` increment,
  holder and target zone are chosen deterministically from the arena id,
  round and serial. The seed avoids repeating the previous zone and, with at
  least two active players, the previous holder.
- **Holder reaches target zone**: `defuse`. Holder earns `defusePoints`
  (`1`) plus `comboBonus` (`1`) when the new streak reaches `comboThreshold`
  (`3`). Defuses and streak increment. The target zone rotates. In solo the
  same player keeps the bomb with a full `soloSec` (`35s`) fuse. In
  multiplayer the bomb passes to another active player, `passes` increments
  and the next fuse is `max(fuseMinSec, fuseSec - passes * fuseStepSec)`
  (`max(15, 40 - 3 * passes)`). The next cycle also increments `serial` and
  `round_no`.
- **Non-holder touches target zone**: `scout`, once per bomb cycle, earns
  `scoutPoints` (`1`). `last_scout_serial` records the cycle; repeats return
  `noop`. A wrong zone or an old zone returns `miss`.
- **Fuse expires in `active`**: `explode`. Holder loses one point but never
  goes below zero, loses the streak, `explosions` increments. Arena enters
  `cooldown` for `pauseSec` (`3s`), with `nextRoundAt = now + pauseSec`.
  During cooldown `/zone` returns `cooldown`. When cooldown ends and active
  players exist, a new round starts with a fresh holder and fuse.
- **No active players**: `activeLogins` are players with
  `last_seen >= now - activeWindowSec` (`30s`). When none poll, state settles
  to `idle` after cooldown; an idle arena ignores `/zone` until `/state` or
  HUD polling wakes it.
- **Solo vs multiplayer** is decided by active player count at transition
  time (`<= 1` is solo). `bestDefuseMs` is tracked for solo only.

## `/zone` status mapping

`applyZone` checks, in order:

1. `phase === 'cooldown'` -> `cooldown`
2. `phase !== 'active'` -> `idle`
3. `zoneId !== targetZone` -> `miss`
4. requester has no player row -> `noop`
5. requester is holder -> `defused`
6. `player.lastScoutSerial === state.serial` -> `noop`
7. otherwise -> `scout`

`handleZoneReport` first runs `settle`; if time-driven transition is due
(explosion/cooldown end) it applies that and returns its outcome text
(`exploded`, `started`, `idle`) instead of scoring the zone touch.

## Config

`configFromEnv(env)` starts from `DEFAULTS` and clamps integer env vars:

| Field | Env var | Default | Clamp |
|---|---|---|---|
| `fuseSec` | `FUSE_SEC` | 40 | 5..600 |
| `soloSec` | `SOLO_SEC` | 35 | 3..600 |
| `fuseMinSec` | `FUSE_MIN_SEC` | 15 | 2..600 (then capped at `fuseSec`) |
| `fuseStepSec` | `FUSE_STEP_SEC` | 3 | 0..60 |
| `pauseSec` | `PAUSE_SEC` | 3 | 1..60 |
| `activeWindowSec` | `ACTIVE_WINDOW_SEC` | 30 | 5..600 |
| `heartbeatSec` | `HEARTBEAT_SEC` | 8 | 1..120 |
| `maxZones` | `MAX_ZONES` | 24 | 1..24 |
| `defusePoints` | `DEFUSE_POINTS` | 1 | 1..10 |
| `scoutPoints` | `SCOUT_POINTS` | 1 | 1..10 |
| `comboThreshold` | `COMBO_THRESHOLD` | 3 | 2..20 |
| `comboBonus` | `COMBO_BONUS` | 1 | 0..10 |

Non-numeric values are ignored; empty/unset uses the default. Change defaults
only in `src/game.js`; per-deploy tuning belongs in `wrangler.toml [vars]`.

## Concurrency model

Multiple players can hit zone triggers at the same instant. State is never
updated by blind `UPDATE`:

1. Read arena row + players.
2. Compute pure transition (state + player updates + optional event).
3. `applyTransition` sends one D1 batch: an `UPDATE arenas ... WHERE
   arena=? AND version=?` writing a fresh `apply_id`, then guarded player
   `UPDATE`s and an event `INSERT` whose `WHERE EXISTS` checks the arena row
   still carries that version and `apply_id`.
4. If `results[0].meta.changes !== 1`, another request won; the loop
   re-reads and retries up to 6 times. All retries exhausted -> `/zone`
   returns `busy`.

Every scoring side effect uses this path (`/state` time transitions too);
never add a separate unguarded write that awards points or events.

Presence (`touchPresence`) is different: it is an idempotent
`INSERT ... ON CONFLICT DO UPDATE last_seen/name`, throttled in memory per
`arena|login` by `heartbeatSec` (force=true for zone reports). Workers scale
across isolates, so the map is only a write damper, not a correctness guard.
Never rate-limit claims by IP: a LAN party shares one IP and must all score.

## Identity

- `login` is cleaned to `[A-Za-z0-9._-]`, max 32 chars, and is the player
  primary key (per arena). Never key scores by nickname.
- `name` is display-only: strip ManiaPlanet formatting codes (`$f00`, `$s`,
  `$w`, `$i`, ...), `$`, angle brackets; collapse spaces; max 60 chars.
  Persisted only when non-empty.
- `/state` JSON does not expose the holder's login, only `isHolder` and
  `holderName`; tests infer holder by polling as each login.
- Leaderboard sort: points desc, defuses desc, explosions asc, then login.
