# MP4 — Forcing / selecting vehicles on a titlepack

## Source of truth (verified this session)

Cloned `github.com/domino54/op-plugin-vehicle-unlock` (MP4 plugin, "VehicleUnlock" by Dommy)
and confirmed the mechanism against the local reflection DBs:

- `Openplanet4.json` (1.29.14):
  - `CGameManiaPlanet.LoadedManiaTitle` → `@CGameManiaTitle`
  - `CGameManiaTitle.VehicleIdentId / VehicleIdentAuthor / VehicleIdentCollection`
    all typed `MwId`
- `OpenplanetCore.json`: `MwId` exposes
  - `string GetName() const`
  - `void SetName(const string&in)`
  - `bool opEquals(const MwId&in)`
  - `MwId(0xffffffff)` resolves to name `"Unassigned"`.

## What VehicleUnlock actually does

To *unlock* the in-game "Select a model" prompt it sets all three to the
unassigned sentinel:

```angelscript
const auto c_unassigned = MwId(0xffffffff); // SetName("Unassigned")
g_app.LoadedManiaTitle.VehicleIdentId       = c_unassigned;
g_app.LoadedManiaTitle.VehicleIdentAuthor   = c_unassigned;
g_app.LoadedManiaTitle.VehicleIdentCollection = c_unassigned;
```

A "CarSelector" is one step further: instead of unassigning, **write the real
vehicle triple** to force a specific car onto the current titlepack
(e.g. any car on TM2 Stadium):

```angelscript
g_app.LoadedManiaTitle.VehicleIdentId.SetName("StadiumCar");
g_app.LoadedManiaTitle.VehicleIdentAuthor.SetName("Nadeo");
g_app.LoadedManiaTitle.VehicleIdentCollection.SetName("Vehicles");
```

## Detecting which vehicle is ACTUALLY driven (read side)

Forcing a car writes the triple above. *Reading* which car the player drives
is a separate problem with a strict trust order — use this chain, strongest
evidence first:

| # | Source | Member | Strength |
|---|--------|--------|----------|
| 1 | Pursuit/server Manialink label | `UILayers[].LocalPage.MainFrame` label containing e.g. `trackmania:canyoncar` | strongest per-player signal |
| 2 | Per-player forced model | `CTrackManiaPlayer.ScriptAPI` → `CTmRaceRulesPlayer.ForceModelId` (cast; may be null) | confirmed |
| 3 | Script-API forced model | `CGamePlaygroundClientScriptAPI.SettingsPlayerModelId` | confirmed |
| 4 | Title-wide force | `CGameManiaPlanet.LoadedManiaTitle.VehicleIdentId.GetName()` | applies to everyone |
| 5 | Map expectation | `CGameCtnChallenge.VehicleName` / `.VehicleAuthor` (`MwId`) | **weakest — an expectation, not an observation** |

### Never infer identity from a name

Do NOT derive the vehicle from `RootMap.CollectionName` / `MapName` or any
other cosmetic string — "…Lagoon…" in a map title says nothing about the car
in the seat. It looks plausible, it type-checks, and it is silently wrong;
the log will show confident transitions like `Unknown -> LagoonCar
(RootMap.CollectionName)` that are actually guesses. Treat the map's
`VehicleName` as *context to display*, never as the answer, and label it
(`guess - not forced`) when nothing better exists.

### Resolve an MwId by rebuilding the hash registry, then canonicalise

`MwId` is a name hash, so you can rebuild the lookup offline without a server:
build a candidate with `SetName(spelling)` and compare `.Value`. Always pass the
matched spelling through your normaliser before returning it — returning the raw
spelling skips alias collapsing.

Canonical 13 idents, with the aliases that are **the same physical car**:

| Canonical key | Also spelled |
|---|---|
| `DesertCar` | `SpeedCar` |
| `SnowCar` | `AlpineCar` |
| `StadiumCar` `CanyonCar` `ValleyCar` `LagoonCar` `IslandCar` `BayCar` `CoastCar` `RallyCar` `TrafficCar` | — |

Ship the aliases in *both* the normaliser and the hash list, or a title forced
with the other spelling resolves to nothing. `TrafficCar` is an unused Nadeo
model but still a valid forced value.

### A resolver that returns "something" defeats the chain

If a helper returns `true` whenever it produced *any* non-empty string, the
caller short-circuits on the first weak candidate and every stronger source
below is dead code. Return `true` only on a recognised identity; on
unrecognised-but-non-empty input, record it as a diagnostic and return `false`
so the chain continues. If an identity is genuinely forced but unrecognised,
surface it as its own labelled state (e.g. show the hex) rather than
collapsing it to `Unknown`.

### Show trust in the UI

Carry a trust/classification string alongside the detected value
(`confirmed` / `title-wide` / `guess - not forced` / `measured 0-100`) and show
it next to the source. When the map expectation disagrees with the detected
vehicle, state the mismatch explicitly — it is the cheapest signal that a
server or CarSelector is forcing something unexpected.

## Known TM2 base vehicles (Collection = `Vehicles`, Author = `Nadeo`)

| Ident | Notes |
|---|---|
| `StadiumCar` | default TM2 Stadium car |
| `CanyonCar`  | TM2 Canyon |
| `ValleyCar`  | TM2 Valley |
| `LagoonCar`  | TM2 Lagoon |
| `TrafficCar` | **unused** Nadeo car (TCRF); shares the Valley model set; Collection `Vehicles`, Author `Nadeo` |

Other ManiaPlanet families use different Collections/Authors (e.g. the
`CarSport`/`CarSnow`/`CarRally`/`CarDesert` families from the VehicleState
`VehicleType` enum) — do **not** assume `Vehicles`/`Nadeo` for those; enumerate
them instead (see below).

## PREFER DYNAMIC ENUMERATION over a hardcoded list

A user rejected a hardcoded "11 vehicles" list and asked for *all* ManiaPlanet
vehicles. Hardcoding MwId triples is fragile (build-specific, easy to get the
Collection/Author wrong and then `SetName` silently does nothing — no error).
Instead enumerate the cars from the installed titlepacks at runtime:

```angelscript
// app.ManiaTitles : MwFastBuffer<CGameManiaTitle@>  (VALUE type — bound-check, never null-check)
for (uint i = 0; i < g_app.ManiaTitles.Length; i++) {
    CGameManiaTitle@ t = g_app.ManiaTitles[i];
    if (t is null) continue;
    string ident = t.VehicleIdentId.GetName();
    if (ident == "" || ident == "Unassigned") continue;
    // offer: ident / t.VehicleIdentCollection.GetName() / t.VehicleIdentAuthor.GetName()
    // (dedupe by the triple so the same car isn't listed twice)
}
```

This surfaces every vehicle actually available in *this* ManiaPlanet install
without guessing values. Still keep the known TM2 base cars as a fallback so the
UI is never empty even before `ManiaTitles` populates.

## Pitfalls

- **Patch takes effect only on re-entering the title / reloading the map.**
  The game reads the vehicle model at title entry, not live — tell the user to
  re-enter the titlepack after Apply.
- **Wrong `SetName` is silent.** If the Ident/Collection/Author string doesn't
  resolve, the game just ignores it (no exception). Verify the triple comes from
  `app.ManiaTitles` or a known-good table.
- **Stadium-only restriction:** per VehicleUnlock notes, Stadium maps still need
  the separate Stadium Unlock patch to use *non*-Stadium cars; the vehicle triple
  alone is enough to force any car the titlepack allows.
- `MwFastBuffer` is a value type — index with `[i]` and `.Length`, never
  `is null` on the buffer.
- Use `Regex::Contains(titleId, "@nadeo(live)?$")` (verified in OpenplanetCore.json)
  to detect Nadeo base titles that force a player model.
