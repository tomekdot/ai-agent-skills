---
name: openplanet-plugin-dev
description: Create, debug, structure, and run Openplanet AngelScript plugins for Trackmania 2020 (TMNEXT) and ManiaPlanet 4 (TM2/MP4). Covers API quirks, AngelScript pitfalls, performance patterns, the launch/verify loop, MP4 API-mismatch fixes, and proven templates. Use when building, debugging, reviewing, or launching Openplanet plugins.
version: 3.0.0
---

# Openplanet Plugin Development

Core guide for Openplanet AngelScript plugins on **TM2020 (TMNEXT)** and
**ManiaPlanet 4 (MP4/TM2)**. Deep material lives in `references/` — load only
what the task needs (index at the bottom).

## Golden rules

1. **Verify API members against the reflection DB before writing code.**
   - **Game Nod classes** live in `<GameDir>/Openplanet4.json` under
     `ns.Game.<Class>.m[]` (entries `n`=name, `t`=type, `p`=parent). Walk it with
     the procedure in `references/static-verify-workflow.md`.
   - **Openplanet script namespaces** (`UI::`, `IO::`, `Time::`, `Json::`,
     `Math::`, `Text::`, `Net::`, `Audio::`, `Icons::`, `getExceptionInfo()`) are
     **NOT in `Openplanet4.json`**. They live in **`OpenplanetCore.json`** (same
     game dir) under `functions[]` (filter by `ns`), `classes[]`, `enums[]`.
     Extraction recipes + verified signatures: `references/api-signatures.md`
     (curated from openplanet.dev/docs; **replaces the pruned
     `openplanet-core-json.md`**). The authoritative quick-lookup for "what does
     this function look like" is `references/api-signatures.md`; the broader
     namespace dump is `references/api-namespaces.md`.
     **Before assuming a built-in exists (e.g. `IO::WriteFile`, `UI::ListBox`,
     `Time::Format(string)`), grep `OpenplanetCore.json`** — false assumptions
     here cost a full kill+relaunch recompile cycle each time.
   - MP4 game-class specifics: `references/mp4-api-verified.md` (editor) and
     `references/mp4-runtime-and-dev-memory.md` (in-race / playground).
   - **A class can appear in the DB with an EMPTY `m[]`** (e.g.
     `ns.Scene.CSceneVehicleVis` is `{"i":...,"s":3464}` with no members). That is
     not a lookup failure — it means the class has no scriptable named members and
     the only way in is raw `Dev::GetOffset*` / `Dev::SetOffset` against its byte
     size. Report that honestly instead of inventing member names.
2. **Target game matters.** TM2020 examples often DON'T compile on MP4 (missing
   UI overloads, missing members, wstring vs string). MP4 specifics:
   `references/mp4-api-verified.md`, `references/mp4-api-mismatches.md`,
   `references/mp4-supplement.md`, `references/mp4-ui-rendering.md`.
3. **Unsigned folder plugins need Developer signature mode.** Launch with
   `ManiaPlanet.exe /openplanet:developer` (or F3 → Developer → Signature Mode).
   Otherwise the log shows `Invalid file hash` + `not suitable for the current
   signature mode` and the plugin silently doesn't appear.
4. **Debug via the log, not the GUI — and read what it actually proves.**
   Clear `Openplanet.log`, launch, wait ~50 s, then grep for `ERR :` /
   `compilation failed` / `Loaded plugin`.
   Full command recipes: `references/launch-and-verify.md`.
   **A clean `Loaded plugin` line is not evidence the feature works** — it only
   means it compiled. Check three separate things and don't conflate them:
   (a) *compiled* — no `ERR :`, load line present;
   (b) *exercised* — the log has fresh entries, so the user actually drove into the
   state the feature covers (a plugin sitting in the menu emits `No playground`
   forever and will happily hide a broken in-race path);
   (c) *correct* — the value shown is the one the user expected.
   Compare the log's mtime against your last edit: if it predates it, the build on
   disk was never reloaded, so any conclusion drawn from that log is about the OLD
   code. When a user reports "it doesn't work", check these in order — most "it's
   broken" reports are (b) or a stale reload, not a defect in the new logic.
5. **A running game holds the compiled state.** After editing sources, kill the
   game (`taskkill /F /IM ManiaPlanet.exe`) and relaunch for a clean recompile —
   stale errors in the log mean the old build, not a failed patch.
   **EXCEPTION — respect a live play session:** if the user is *actively playing*
   in the running game, **do NOT kill/relaunch** (user: "nie rób kill ManiaPlanet bo
   jak gram"). Instead: make the source edits on disk, read `Openplanet.log` to
   verify, and let the user reload themselves (`F3 → Developer → Reload Scripts`)
   or restart when they finish playing. Never kill the game out from under them.
6. **Null-safe editor access.** Route all `App.Editor` access through one
   gateway that re-checks every handle each frame; wrap each UI module in
   try/catch. Proven skeleton: `references/mapforge-architecture.md`.
7. **Cross-game (TMNEXT + MP4) plugins.** One plugin can target BOTH games via
   the predefined `TMNEXT` / `MP4` preprocessor defines (Openplanet injects them
   per-game; no `info.toml` flag needed). `CGameCtnApp` is the shared base, so
   `app.Switcher.ModuleStack`, `app.RootMap`, `app.Editor`, `app.CurrentPlayground`
   work on BOTH. Gate TMNEXT-only API (`cast<CTrackManiaMenus>`,
   `NGameLoadProgress::EState`, `app.LoadProgress`) behind `#if TMNEXT` and add an
   `#elif MP4` branch. **Keep TMNEXT and MP4 pause reasons/settings SEPARATE** —
   do NOT collapse `Pause In Menu` + `Pause While Loading` into one
   `inMenuOrLoading` check (Copilot flagged exactly this in the green-timer port:
   a combined `ModuleStack<1 || RootMap is null` with `return true` always reports
   "Loading Screen" and lets "menu" setting pause during load). Correct MP4 form:
   `bool inMenu = app.Switcher.ModuleStack.Length < 1;`
   `bool inLoading = !inMenu && app.RootMap is null;` then two separate `if`s.
   Deprecated calls to fix while porting: `nvg::LoadFont("x.ttf", true, true)` →
   `nvg::LoadFont("x.ttf")`; `Time::Format(int, bool, bool, bool)` →
   `Time::Format(uint64, bool fractions, bool forceMinutes, bool forceHours, bool short)`.
   Verified pattern, shared-member list, deprecated fixes, and the
   `nvg::LoadFont` root-path pitfall: `references/crossgame-tmnext-mp4.md`.
 8. **Never hardcode memory offsets you did not verify on THIS build.** `Dev::`
 read/write/hook is fully available on MP4, but offsets are build-specific.
 Discover them with a live correlation panel, freeze them behind a load-time
 self-check (re-read a known field and compare it to a reflected value), and
 fall back to read-only mode when the check fails — a bad `SetOffset` into a
 physics object crashes the game, not just the plugin. Procedure:
 `references/mp4-runtime-and-dev-memory.md` §6.
 9. **A plugin whose logic lives in a bundled native `.dll` is a REWRITE, not a
 port.** Unpack the `.op` (it is a ZIP) and check whether the `.as` files are
 just an `Import::GetLibrary` shell. If so, say that up front instead of
 promising a port — the offsets target a different executable and no sources
 ship in the package. Analysis recipe + verdict/brief template:
 `references/op-package-analysis-and-porting.md`.
 10. **Prefer dynamic, runtime-observed game state over static/parsed lists.**
 The user explicitly asks for this ("statyczne checkpointy → zrób dynamiczne").
 Example: bucket by the live `CurTriggerIndex` the driver actually crosses
 rather than a precomputed checkpoint table; it adapts to any map, multilap
 included. See `references/mp4-runtime-and-dev-memory.md` §7. Offer the static
 form as an explicitly-labelled *fallback* in the same module, never as the
 primary design — the user accepts "static if dynamic proves impossible", which
 is not the same as being handed static first.
 11. **In-plugin AngelScript beats any external process for reading game
 state.** When asked "can this be done in Python / .NET instead", the deciding
 fact is pointer acquisition: Openplanet hands you the live nod via `GetApp()`
 for free, so `Dev::GetOffset(nod, off)` is one line. An external Python
 `ctypes`/`pymem` or .NET process must first *find* that same object by scanning
 process memory — hours of work for something already solved. Answer with that
 comparison (a 3-row table works well), then keep Python for offline tooling:
 reflection-DB queries, code generation, Kanban seeding, and the static
 pre-flight gate. Do not accept "rewrite it in Python" as a way to avoid .NET
 when the real answer is "neither — it belongs in the plugin".
 12. **Stage delivery as Tier 1 (safe) then Tier 2 (memory writes).** Tier 1 =
 read-only reflection + teleport-style restore, ships immediately and cannot
 crash the game. Tier 2 = velocity/physics restore via `Dev::SetOffset`, gated
 behind a load-time offset self-check with automatic Tier-1 fallback. Ship and
 verify Tier 1 first; it also proves the nod chain before you build anything on
 top of it. A read-only telemetry tab is the cheapest possible proof that the
 whole context chain resolves — build it first and ask the user to confirm the
 numbers move before writing further modules.
 13. **Read the identity itself, never a proxy for it.** When a plugin must
 report *what the game currently is* (vehicle, map, mode, title), resolve it
 from the member that actually holds the value and order your sources by
 strength. Deriving it from a convenient cosmetic string — map name, collection
 name, filename, label text — type-checks, looks plausible, and is silently
 wrong forever; the log fills with confident transitions that are really
 guesses. Two corollaries: a resolver helper must return success **only** on a
 recognised value, or the first weak candidate short-circuits the chain and
 every stronger source becomes dead code; and carry a trust/classification
 string alongside the result so the UI can show `confirmed` vs `guess`.
 **Verify the first member in your chain exists before building on it** — a
 member name carried over from another game version reads as `""` every frame
 and quietly pushes you down to the weakest source.
 `references/mp4-vehicle-unlock.md` has the worked 5-source vehicle chain and
 the alias table; `references/review-failure-ledger.md` is the review-side
 checklist for the same class of defect.
 14. **A fix you cannot observe is not verified — and say so.** After editing,
 confirm the change is reachable and correct *in the running game*, not merely
 static-clean. If the user is mid-session, the edits land on disk and the user
 reloads; state plainly which of the three states (compiled / exercised /
 correct) you actually confirmed and which one still needs them in-game. Do not
 present a static pass as a working fix, and do not claim the feature works when
 the only evidence is that the file parses. Likewise, when you add a gate that
 will suppress a path (staleness, confidence floor, feature flag), expect the
 next report to be "it shows nothing" — make the suppressed state visible with
 its reason and its remedy rather than a bare blank.
 15. **Rank the HUD by trust, and never let a derived guess outrank a confirmed
 readout.** When a plugin has both a value the game reports directly and a value
 it inferred or got from an external model, the confirmed one is the headline and
 the inferred one is a demoted, explicitly-labelled line (`Model guess: … 42%`).
 A user who reports "detection doesn't work" is often seeing the *demoted* source
 promoted, or the headline field left showing a status word ("unknown", "waiting")
 while the real value sits in a status block further down — check which value the
 top of the window actually binds before touching the detection logic. Two layout
 rules that follow from this: never put the primary readout below training
 controls and status lines, and never size a window to its first draft —
 `UI::SetNextWindowSize(260,160)` on content that grew into a thumbnail and a
 button is what clips a `SameLine()` pair at the window edge. Reserve the honest
 verdict for the case where there is genuinely nothing (offline report, killed
 model, no data yet) and label it as such.
 16. **A stale artifact is worse than a missing one.** When you enable a data path
 that was previously dead (fixing a producer/consumer path mismatch, wiring a
 file that nothing wrote before), the first thing the consumer sees may be an
 ancient leftover from months ago, and it will render as if it were live. Before
 enabling the read path, inspect any existing file's age and contents, delete or
 quarantine it, and add a freshness gate in the consumer. Deleting the artifact
 afterwards is not enough on its own — the gate is what prevents the next one.
 See `references/patterns-performance-ui.md` for the shared-storage contract.
 17. **Score a learned model against ground truth, live, before trusting any
 accuracy number.** When the game itself exposes the authoritative value (the
 forced vehicle, the current mode), that is a free labelled stream: compare each
 fresh prediction against it while the user drives, and surface agree/disagree
 plus a running tally instead of an offline classification report that goes stale
 the moment new data arrives. Three rules make the number honest: gate any
 verdict behind a minimum sample count (one lucky frame is not evidence), reset
 the tally when the ground-truth value changes (per-class accuracy is a different
 number than the average), and exclude derived/guessed ground truth from the
 comparison or the metric measures nothing.
 18. **A multi-file edit is a transaction — never leave it half-applied.** When
 a change spans an interface, apply *every* side in one go: a count constant, its
 `switch`/`array` list, the call sites, and any helper that resets the new state.
 Shipping one without the others type-checks and looks finished, and the user
 discovers it when the dropdown shows blank entries. This fails silently in
 AngelScript because there is no compiler between you and the reload.
 **Re-read the requirement back against the code before reporting done** — if the
 request was "all vehicles available to add one by one", the deliverable is
 provable by counting entries, so count them and show the count. When a user says
 a change is incomplete, treat it as a signal that the same class of omission is
 probably elsewhere in the diff: go re-audit the whole transaction rather than
 patching the one spot named, and  state plainly which parts you re-checked.
19. **An alternate "theme" means one layout with a different palette, not a second layout.** When asked for a second visual theme (glass, match HUD, dark/light), keep the existing window structure, tabs, grid and cards unchanged. Centralize every colour, alpha and corner radius in one palette struct selected by a persisted `[Setting]` enum, and have layout functions read only from that palette. Do not clone the UI into a scoreboard/HUD-shaped replacement unless the user explicitly says the layout should change — rebuilding the layout reads as ignoring the request, while a palette swap switches live without recompiling.
20. **Schedule-triggered behaviour must be scoped to an explicit environment gate.** Any timer/clock-driven restart, upload or state mutation gets a `[Setting]` identifying the intended scope (server keyword, environment, channel). Empty scope means the automatic path is OFF; leave manual hotkeys/buttons ungated because the player initiated them. A time-only trigger fires on every machine and surprises the user.
21. **Make live health visible in the UI, not only in an admin debug panel.** For network sync, backend/D1 connection and game-state detection (map name → event day), the player wants to see *whether it works right now*. Put a compact truthful status in an always-visible surface (footer/status line): `Offline`, `Syncing`, `Connected - synced Xs ago`, `Results error - open Debug`, and a `GOAL HUNT MAP: #N detected / not detected` card. Mirror the same fields into one searchable log line and a small admin panel with a rolling error list. Do not derive the status from the configured mode alone — a failed HTTP call must not keep displaying `Connected`. Out-of-season dates are expected state, not an error; label them as such instead of letting the user read them as a broken plugin.

22. **Dashboard design for this user: primary surface first, chrome minimal.**
   Across redesign iterations the user consistently strips dashboard chrome:
   sidebar navigation becomes a compact tab bar; secondary detail panels shrink
   to a thin strip and then get removed entirely — per-item facts move onto the
   items themselves (tile/bar captions) and their tooltips, leaving one thin
   action bar (identity + status + action button) under the primary grid. Start
   new dashboard work from that shape: frosted-glass tiles with sharp corners,
   distinct status colours, no scrollbars, a compact default window, and
   information on the primary surface rather than in side panels. UI wording:
   `|` separators, units spelled out (`56% lit`, `pts`), times as
   `Bonus 20:00 CET (19:00 UTC)`, short factual tone, no exclamation marks.
   When the user shows a screenshot and asks for that size as the default,
   measure the window in the image and convert via OverlayScale
   (`openplanet-anglescript-pitfalls` #26) — saved ini sizes are stale.
   Further standing preferences from later iterations: ALL text white/light —
   never black-on-white; active tabs and the primary CTA use a DEEP DARK pill +
   white text + strong frame (a light pill washes out at low glass opacity);
   destructive actions (reset/trash) get a crimson-tinted icon at rest, a solid
   crimson fill when armed (two-press confirm), and extra gap from safe actions;
   panel action buttons are centred, not left-aligned; never show the same number
   on two surfaces (a header progress strip duplicating footer totals gets removed
   — the selected day lives only in the day bar, totals only in the footer with
   icon anchors); the footer is a THIN strip (tight ItemSpacing, a small dummy gap
   instead of a full Separator). When the user asks "is this good or can it be
   better", audit for duplicated info and flat value strings first — those are
   their recurring complaints.

23. **A dashboard that sizes itself must also pin its own scrollbars.** Reserve
   exactly the space each fixed section consumes - measure it
   (`UI::MeasureString("X").y` plus the item spacing) instead of keeping a magic
   constant - and floor the leftover height to whole pixels. In ImGui a window
   scrollbar is not cosmetic: when it appears it narrows the content, the
   narrower content re-wraps the toolbar, the wrapped toolbar gets taller, and
   the scrollbar toggles again - the layout visibly flickers while the user
   drags the window edge. Consequences: give a self-sizing shell
   `NoScrollbar | NoScrollWithMouse`, allow exactly ONE scrolling owner per
   panel (the table inside a child, not the child too), and never inflate a
   panel width past `GetContentRegionAvail()` (a horizontal scrollbar costs
   height the same way). The same applies to auto-repositioning: an
   "if off-screen, snap back" check must be skipped while
   `UI::IsMouseDragging()` is true, or it fights the user's resize and the
   window jumps. Verify the fix by resizing in game - a static pass only proves
   it compiles.

## Project documentation convention (where knowledge lives)

For OpenPlanet plugin projects **on disk**, the user's preferred layout:

- **`IDEA.md` (project root) = project catalog only.** List *what each plugin/project
  does* (name → one-line description + module map). It is NOT a dumping ground for
  API knowledge or verified facts.
- **API knowledge → `README.md` + this skill's `references/`** (esp.
  `references/mp4-api-verified.md`). Put the verified member list, error→fix table,
  and the "no `MapForge.*` SDK / no Lua-C# / `MwFastBuffer` is a value type" facts in
  README (a summary) and in `references/`.
- Do **not** keep API facts in `IDEA.md`; keep `IDEA.md` a plain index so a future
  session finds projects fast without re-learning the API.
- **Repo `AGENTS.md` must track the layout.** After a redesign changes the dashboard
  shape, update its layout bullets in the same iteration — the user reads it as the
  source of truth and complains when it still describes a removed sidebar or a
  hardcoded version. Never hardcode the current version in docs; point at
  `info.toml` as the single source of truth (bumped per release tag). Writes to
  AGENTS.md can be approval-gated (protected agent-instruction file); if a write is
  blocked, do not retry through another path — note it in the handoff.

## Plugin skeleton (callback style)

```
MyPlugin/
├── info.toml        # metadata (see references/launch-and-verify.md §info.toml)
└── src/
    ├── Main.as      # Main(), Render(), RenderMenu(), OnDestroyed()
    ├── Core/        # context/gateway, module manager
    └── Modules/     # one feature per file
```

```angelscript
// Main.as — minimal
[Setting name="Show window"] bool S_ShowWindow = true;

void Main() { /* init; yield in loops */ }

void RenderMenu() {
    if (UI::MenuItem("\\$0f0" + Icons::Wrench + " MyPlugin", "", S_ShowWindow))
        S_ShowWindow = !S_ShowWindow;
}

void Render() {
    if (!S_ShowWindow) return;
    if (UI::Begin("MyPlugin", S_ShowWindow)) {
        // guard editor access every frame:
        auto app = cast<CGameCtnApp>(GetApp());
        auto editor = cast<CGameCtnEditorFree>(app.Editor);
        if (editor is null) UI::Text("Open the map editor.");
        else { /* modules */ }
    }
    UI::End();
}
```

`info.toml` minimum:

```toml
[meta]
name = "MyPlugin"
author = "you"
category = "Map Editing"
version = "1.0.0"

[script]
timeout = 5000
```

## Top MP4 compile-error killers (details in references/mp4-api-verified.md)

- `tostring(uint)` ambiguous → `Text::Format("%d", int(v))`
- no `char()` / char literals → byte math (`'A'`=65, `'Z'`=90)
- `MwFastBuffer` is a value type → never `Buf is null`
- ternary `cond ? x.Name : "?"` with `wstring Name` → `string(x.Name)` both branches
- `UI::InputInt3`, `UI::Columns`, flag args on `CollapsingHeader` → don't exist;
  for 3-column layouts use `BeginChild`+`SameLine`+three `UI::InputInt`.
- no `string::ToLower` → manual byte compare helper (it moved to `Text::ToLower`? no —
  `string` has a `.ToLower()` *instance* method; the free function `string::ToLower` is gone)
- `UI::BeginTable` / `UI::BeginTabBar` / `UI::ListBox` **DO exist** (verified against
  openplanet.dev/docs, 2026-08) — see `references/api-signatures.md` for exact signatures.
  The real gotchas there: `BeginTabBar(id, flags)` returns `bool` per docs but has been
  observed returning `void` in some MP4 beta builds (see pitfalls §18.10) — safest is the
  void-call form; `BeginTable(id, columns, flags, outer_size)` and `ListBox(id, size)` are
  fine. Don't avoid them based on an old "doesn't exist" claim.

## Reference index (load on demand)

| File | When to load |
|---|---|
| `references/mp4-api-verified.md` | **Always for MP4 EDITOR work** — verified member list + error→fix table |
| `references/mp4-vehicle-unlock.md` | **Forcing/selecting vehicles on MP4 titlepacks** — VehicleUnlock `MwId` mechanism, known TM2 car triples, dynamic enumeration via `app.ManiaTitles`, silent-failure + re-enter-title pitfalls. **Plus the READ side:** the 5-source "which car am I actually driving" trust chain, why map-name inference is always wrong, `DesertCar`/`SpeedCar` + `SnowCar`/`AlpineCar` alias collapsing, and the resolver-must-return-false-on-unknown rule. Load it for ANY vehicle identification or display task. |
| `references/mp4-runtime-and-dev-memory.md` | **Always for MP4 IN-RACE work** (trainers, HUDs, telemetry, save-state) — playground nod chain, `CTrackManiaPlayer` / `CTrackManiaScriptPlayer` (~120 verified members incl. driver inputs, gear, rpm), the `CSceneVehicleVis` reflection gap (size 3464, no members), full `Dev::` read/write/hook surface, the offset-hunting procedure, and the dynamic-checkpoint pattern |
| `references/mp4-trainer-scaffold.md` | **Building an in-race trainer/HUD on MP4.** Session-verified nod chain (`GetApp → CurrentPlayground → GameTerminals[0].GUIPlayer → cast CTrackManiaPlayer → ScriptAPI`), 41 confirmed members with types, `ERaceState` values, the `CGameWaypointSpecialProperty` lives-in-`GameData`-not-`Game` trap, the dynamic `CurTriggerIndex` checkpoint pattern with multilap bucket formula + static scan fallback, the `Core/Modules` scaffold that compiles, and the de-risking build order (telemetry tab first as proof the chain resolves). |
| `references/op-package-analysis-and-porting.md` | User drops a compiled `.op` and asks "can this run on ManiaPlanet?" — unzip pitfalls, telling a script plugin from a native-DLL plugin, fingerprinting the DLL without a disassembler, recovering structs from the bridge, port-vs-rewrite verdict + the port-brief deliverable template |
| `references/mp4-api-mismatches.md` | More MP4 error→fix cases (time API, ISO 8601, session notes) |
| `references/mp4-supplement.md` | MP4/TM2 platform supplement (differences vs TM2020) |
| `references/mp4-ui-rendering.md` | MP4 UI limits (no images, layout primitives that work) |
| `references/api-quirks-and-pitfalls.md` | General AngelScript/Openplanet quirks (both games) |
| `references/patterns-performance-ui.md` | Performance, diagnostic UI, NanoVG, JSON persistence, public API namespace. **Also the shared-storage contract:** `IO::FromStorageFolder` binds to the running plugin's FOLDER name (rename orphans every path; external writers must target the right one), and shared files must be **freshness-gated, not just existence-checked** — a producer process that stops leaves a file that renders as live state forever. Compare producer `timestamp` against `Time::Stamp()`, never `Time::Now`. |
| `references/api-namespaces.md` | Namespace/function reference (UI, Time, Text, IO, Net, Json, and more) |
| `references/api-signatures.md` | **Curated signatures from openplanet.dev/docs (2026-08)** — Net/UI/Json/IO/Text/string/Time/Meta. Replaces the pruned `openplanet-core-json.md`; the authoritative quick-lookup for "what does this function look like". **Two entries are correctness traps, read before using:** `Json::Value`'s `string()` conversion *throws* on a number/bool (always `GetType()`-check first), and `Time::Stamp` / `Time::Now` / `Time::Parse` are three different things (wall-clock seconds vs ms-since-start vs an `Info` struct). |
| `references/openplanet-docs-fetch.md` | How to fetch fresh API pages + the live plugin list from openplanet.dev (headless curl/python — `/api/plugins` JSON, not the JS `/plugins/` page; `.op` = ZIP). Use when bundled dumps are stale. |
| `references/launch-and-verify.md` | info.toml reference + launch/kill/reload/log-verify command recipes |
| `references/worker-d1-backend.md` | Cloudflare Worker + D1 backend — idempotent runtime schema migration, legacy row normalization, and an offline integration test with Node `node:sqlite` D1 stub |
| `references/mapforge-architecture.md` | Proven MP4 editor-plugin skeleton (module registry + safe context) |
| `references/static-verify-workflow.md` | No-compiler static verification pass for .as + grid/array block-replication pattern. **When grepping for forbidden natives, strip `/* */` and `//` comments first** — a naive scan flags legitimate mentions *inside* comments (e.g. a doc line "no char() literals on MP4") as false positives. Also: prove the gate is non-vacuous by injecting a known-bad construct into a sandbox copy and asserting FAIL before trusting a CLEAN verdict; re-check arity at every call site after widening a function signature; and after any `patch` to indentation-sensitive code, re-read the region and re-run the syntax check, because the patch tool silently re-indents replacement blocks (2 attempts max, then repair by line index). |
| `references/crossgame-tmnext-mp4.md` | **Cross-game TMNEXT+MP4 plugins** — `#if TMNEXT`/`#elif MP4` pattern, shared `CGameCtnApp` members (Switcher/RootMap/Editor/CurrentPlayground), MP4 menu/load detection, deprecated-API fixes, `.op`-is-zip build workaround, and the `nvg::LoadFont` root-path pitfall. Read BEFORE porting any TMNEXT plugin to MP4. |
| `scripts/verify-mp4-branch.py` | Static pre-load guard: extracts the `#elif MP4`/`#else` branch and checks it has no forbidden TMNEXT symbols and only `app.X` members present in `Openplanet4.json`. Run before the in-game kill+relaunch. |
| `references/openplanet-core-json.md` | **DEPRECATED — superseded by `references/api-signatures.md`** (pruned/lost in a prior session; the curated docs-dump signatures now live in `api-signatures.md`). Source note: Openplanet built-in namespaces live in `OpenplanetCore.json` (not `Openplanet4.json`). Kept only as a fallback for the old `IO::CreateFolder`/`Time::FormatString` notes. |
| `scripts/hermes-verify-mapforge.sh` | Re-runnable ad-hoc load-check: greps `Openplanet.log` for clean `Loaded plugin` + zero `ERR :`/`compilation failed`, confirms 18 module files present & registered. Use after kill+relaunch to prove a clean compile (AngelScript has no offline compiler). |
| `scripts/static-preflight-plugin.py` | **Run BEFORE every kill+relaunch.** Generic static gate over a whole plugin tree: brace/paren balance, every `handle.Member` resolved against `Openplanet4.json` (walking the `p` parent chain), forbidden-native scan on comment-stripped source, `Icons::` allowlist, and module-registered-vs-defined cross-check. Adapt `ROOT`/`PLUGIN`/`HANDLE_TYPES` at the top. Two hard-won details baked in: handle regexes need a `(?<![\w.])` guard (else `s.` matches the tail of `m_modules.Length` and emits phantom errors), and you must prove the gate non-vacuous by injecting `UI::BeginTable` into a sandbox copy and asserting FAIL. |
| `references/plugin-standardization.md` | Naming/structure conventions |
| `references/openplanet-ui-menu-and-scaling.md` | Menu integration + UI scaling |
| `references/plugin-cleanup-recipes.md` | Removing features/plugins cleanly, visibility recipes, and renaming a folder plugin while the game is running (copy tree + storage, disable old `info.toml`, keep backend identifiers) |
| `references/feedback-map-uid.md` | ManiaPlanet feedback page map-UID extraction |
| `references/blockable-input-callbacks-mp4.md` | **Trainer hotkey input layer** — `BlockableInputCallbacks` on MP4: verified import surface (`RegisterCallback`/`UnregisterCallbacks`, `SetInputBlocked`, `VirtualKeyToKeyboardInput`), `KeyboardInput` F5=0x3F/F6=0x40/F8=0x42 enum values, `PadInput`/`InputDecision`, its `[script] module/exports/shared_exports` manifest shape, and the zero-dep `OnKeyPress` fallback |
| `references/openplanet-docs-dump.md` | Raw Openplanet docs dump (search only when the above fail) |
| `references/review-failure-ledger.md` | **Reviewing a finished plugin/PR/release.** Mechanism checklist of subtle runtime/state/lifecycle/UI/architecture/sync failures (UI containment, state desync, transactional mutation, architecture erosion, network mismatch). Use as a grading checklist, not a keyword linter. Imported from XertroV/openplanet-reviewer (CC0/Unlicense) — see header in file. |
| `references/review-evidence-precedents.md` | **Review evidence + concrete fault probes.** Evidence grades (Demonstrated / Confirmed source invariant / Hypothesis), real project-local precedents (`tm-bosslike`, `Map Together`, `Dips++`) with `path:line` fault fixtures, and the network fault-matrix. Load when a review branch needs a concrete probe or a precedent. Imported from XertroV/openplanet-reviewer (CC0/Unlicense) — see header in file. |
