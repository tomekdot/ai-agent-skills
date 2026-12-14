---
name: goaladvent-ui
description: Build, change and review the GoalAdvent 2026 dashboard UI in Openplanet AngelScript. Use for any work on src/UI.as, Theme.as, Config.as settings, tiles, tabs, day bar, HUD, tooltips, colours, resize behaviour or visual QA in the goaladvent-dev repo.
version: 1.0.0
---

# GoalAdvent 2026 UI

Project: `C:\Users\tomekdot\Openplanet4\Plugins\goaladvent-dev`.
Display name `GoalAdvent 2026`; folder/package id stays `goaladvent-dev`.
Read `AGENTS.md` in the repo first — it is the source of truth for rules.

## Golden rules

1. **Do not redesign colours on your own.** The approved look is the grey glass
   one: `tileBg = white 0.09`, `tileSelectedBg = white 0.22`, `tileFooter =
   black 0.20`, `tileEdge = white 0.16`, bright active tab, grey inactive tabs
   (`LEADERBOARD`, `LIVE FEED`, `BOUNTIES`, `FINALE`). The user repeatedly
   rejected darker and brighter variants. Change one value at a time, reload,
   and ask before changing another.
2. **No corner badges on tiles.** No white check circle, no tier dot. DONE is
   the centre icon + `DONE` caption; best-run tier is the border colour.
3. **Palette only.** UI code reads `g_palette.*` and wrappers (`Gold()`,
   `Emerald()`, `TextMain()`, `TextMuted()`). No hardcoded colours in layout
   functions. Keep glass backgrounds neutral (`R == G == B`).
4. **AngelScript build is MP4 1.29.14.** Verify every native against
   `C:\Users\tomekdot\Openplanet4\OpenplanetCore.json`. Absent here: `I2S()`,
   `UI::TextColored()`, `UI::CalcTextSize()`, `GetCursorPosX()`, `Json::Type::Bool`
   (use `Boolean`). `&out`/`&inout` on primitives and `vec4` is rejected.
5. **English everywhere** in code, comments, UI strings and docs. Chat may be
   Polish. No non-ASCII in `src/*.as` or `backend/*`. No `**` around paths in
   chat. Never kill `ManiaPlanet.exe`.

## Layout facts (verified)

- Window: manually resizable. `SetNextWindowSize(..., Cond::FirstUseEver)`;
  seed `(S_ShowDayDetails ? 820 : 650) x 620 * UiK()`;
  `SetNextWindowSizeConstraints(700/560 x 460/400 * UiK(), 4000, 4000)`.
  No `NoResize`.
- Tab row: five tabs plus a sync button. Measure the whole row; if it does not
  fit, drop the icons (`showTabIcons`) instead of clipping. Tab colours from
  `g_palette.tabBg`, `tabActiveBg`, `tabActiveText`, `tabHoverBg`.
- Day bar (`RenderDayBar`): title on the left, action button up to 70% of the
  row, 6 px inset at the right border, lifted 8 px (`rowStart.y - 8*UiK()`) so
  its label lines up with the title. Grid reserve is `-48*UiK()` with a
  `12*UiK()` dummy before the bar. `FitLabel3()` gives a stub (`LOCKED`/`NEXT`/
  `OPEN`) when even the short label does not fit.
- Rest days: no `Pursuit night` under the title. Tile says `REST`; day details
  carry `PURSUIT BONUS | 20:00 CET (19:00 UTC)`. `NextGoalHuntDay()` drives the
  disabled button.
- Grid: 5x5, absolute column positions from `GetContentRegionAvail()`, never
  `SameLine()`. Tile height from available column height; `Dummy()` after the
  last row.
- Typography: `FS_LABEL` 13, `FS_BODY` 15, `FS_TITLE` 18 px, driven by
  `S_UiScale` (1.0-2.0, default 1.25). Geometry always `UiK()`. Separator is
  ` | `; spell out units; no exclamation marks.
- Every `PushStyleColor`/`PushStyleVar` needs a matching pop in the same
  function, including failed `BeginTable` and early returns. `PushDashboardStyle()`
  = 15 colours + 12 vars.

## Checkpoint rules

- `ClampCp()`, `CpTier()`, `CpTierLabel()`, `BestCp()` in `Calendar.as` are the
  single source for tiles, HUD, details and tooltip. `BestCp()` uses live
  `g_sessionCp` only for `g_activeDay`.
- Tiers are visual only: `GOAL_CP` 10 = completed/emerald, `SILVER_CP` 15,
  `GOLD_CP` 30. Points stay 100 / 300 / bounty 150. `MAX_CP` 250 must match the
  worker. Never write 15 or 30 as literals in UI.
   Counting continues past 10 up to 30 and beyond. A new arena round is
   detected when the newest checkpoint time drops (`g_lastCpTime <
   g_prevCpTime`); the buffer and RaceState alone can miss it. Persist the
   full run in `SaveProgress()` after a successful submit.
   Read `player.ScriptAPI.CurTriggerIndex` as the live CP count; the
   `CurRace.Checkpoints` buffer can keep growing across arena rounds.
   Never use `CurTriggerIndex` as the count: some arenas advance it twice
   `g_mapCpPassed` credits each checkpoint number once per lap; clear it
   only on a `CurLapIndex` change, not on a trigger jump or respawn.
   On RaceState Finished, submit the pending CP immediately; the debounce
   timer should not delay the final leaderboard update.
   for one checkpoint. Use it only as a new-round signal.

## Map detection

- `TrackMania\GoalHuntArena` in `MapType` is the authoritative Goal Hunt signal.
  It bypasses `OnEventServer()` (titlepack/keyword gate) in `DetectGoalHuntDay()`;
  map names still need the gate. Without this bypass a Pursuit server with a
  non-listed titlepack reports `detected=0`.
   Order: override -> explicit number in the map name -> server UID map ->
   local `S_MapUidDays` -> MapType -> UTC day. A name number beats a stale
   server mapping.
  MapType -> UTC day. Outside the event window, a real Goal Hunt map with no
  number falls back to `g_selectedDay`, never 0.
- `S_QaPreview > 0` disables `TrackGoalHunt()` and submits; reset it to 0 before
  testing real detection/CP tracking.
- To clear a save polluted by preview data: create `.qa-clean-slate` in the
  plugin folder, reload; the marker is consumed, preview is set to 0 and a
  fresh empty save is written. Delete any temporary `S_QaPreview` line from
  `Settings.ini` as well.
- MP4 `TitleId` carries an author suffix (observed `Pursuit@domino54`).
  `TitleIdBase()` in `GoalHunt.as` strips from `@` and allowed entries match
  by prefix, so a bare `Pursuit` setting accepts `PursuitStadium@author` too.

## Settings and runtime traps

- There is no in-plugin settings window: `[Setting]` globals in `Config.as`
  are edited in Openplanet -> Settings -> Plugins -> GoalAdvent 2026.
- Openplanet caches settings until a **full game restart**. A newly added
  `[Setting]` cannot be tested by editing `Settings.ini` + reload. To test,
  temporarily change the default value in `Config.as`, reload, then restore it
  to 0/false and remove any temporary line from `Settings.ini`.
- Reload: `Ctrl+R` reloads the plugin named in `Settings.ini`
  `LastReloadedPluginSource`, or drop `.agent-reload` in the plugin folder and
  wait ~7 s. If compilation fails, the marker is not consumed — use `Ctrl+R`.
- `S_QaPreview` (0 off, 1 all days, 2 tier mix, 3 finale only) fills mock
  progress for visual review. `SaveProgress()`, `TrackGoalHunt()` and submits
  are disabled while it is on. Always reset it to 0 afterwards.
- Foreground screenshots of the game often come back black; do not claim a
  visual change is confirmed. Ask the user to look at it.

## Verification loop (run every time)

```
node tests/qa_checks.js          # gate; writes tests/qa-result.json (passed/failed)
node C:\Users\tomekdot\AppData\Local\Temp\opencode\goaladvent_check.js
node C:\Users\tomekdot\AppData\Local\Temp\opencode\goalmas_check.js
node C:\Users\tomekdot\AppData\Local\Temp\opencode\ui_balance.js
node C:\Users\tomekdot\AppData\Local\Temp\opencode\ui_style_stack_all.js
node C:\Users\tomekdot\AppData\Local\Temp\opencode\ascii_check.js
```
Then reload and grep `Openplanet.log` for `Loaded plugin 'goaladvent-dev'` and
`ERR :`. Success means no new errors. The debug panel shows `qa=passed` and
`qaPreview=0` from `DebugStateLine()`.

## Release / versioning

- Dev builds only: `info.toml` version and tag use `-dev` (`v0.6.0-dev`). Tag
  must equal `info.toml` exactly; `PLUGIN_VERSION` in `Config.as` stays in sync.
- Each release bumps the patch by one (`0.6.0-dev` -> `0.6.1-dev`). Minor bumps
  only for a deliberate milestone.
- One clean commit per release: `release(goaladvent): <version> - <what changed>`
  with a detailed body. Push `main`, push the `v*` tag from `main`, then
  `gh run watch` the `Build and publish plugin package` workflow and verify the
  `goaladvent-dev.op` asset with `gh release view`.
- Worker changes need a separate `npx wrangler deploy` from `backend/`.

## Files

| Path | Role |
|---|---|
| `src/UI.as` | Dashboard, tabs, tiles, day bar, HUD, tooltips |
| `src/Theme.as` | `ThemePalette`, `RefreshPalette()` |
| `src/Config.as` | Settings, tuning constants, globals |
| `src/Calendar.as` | Day data, date rules, CP accessors, save/load |
| `src/GoalHunt.as` | Detection, CP tracking, submit path |
| `src/Sync.as` | `/state` parsing, server clock mirror, reset epoch |
| `backend/worker.js` | `/state`, `/submit`, `/admin`, `/admin/reset` |
| `tests/qa_checks.js` | QA gate, writes `tests/qa-result.json` |
