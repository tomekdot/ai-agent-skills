# MP4 Vehicle CarSelector — verified pitfalls & mechanism

Condensed from a real VehicleCarSelector plugin build on Openplanet 1.29.14 (MP4).
All facts verified against `Openplanet4.json` / `OpenplanetCore.json` in the game dir.

## 1. `UI::ListBox` does NOT exist on MP4 1.29.14
Compiles to: `ERR : No matching symbol 'UI::ListBox'` → `Script compilation failed!`
Older docs / skill notes claiming `ListBox(id, size)` exists are WRONG for this build.

Verified present in `OpenplanetCore.json`: `BeginListBox`, `EndListBox`, `Selectable`.
`UI::Combo` is also absent; `BeginCombo`/`EndCombo` exist if a dropdown is needed.

Recipe (replaces `UI::ListBox`):
```angelscript
if (UI::BeginListBox("Vehicle", vec2(0, 200))) {
    for (uint i = 0; i < g_items.Length; i++) {
        bool selected = (int(i) == g_selected);
        if (UI::Selectable(g_items[i].Label, selected)) {
            g_selected = int(i);
        }
    }
    UI::EndListBox();
}
```

## 2. TM `$`-markup in the F3 menu
`"$fc9"` / `"$z"` (TrackMania color codes) render fine inside `UI::Text` /
`UI::TextWrapped` (in the plugin window) but show up LITERALLY as `$fc9`
inside `UI::MenuItem` (the F3 overlay menu).
Fix: use `Icons::Car + "  Label"` (font icon + plain text) in menu items.
For color in a menu, wrap with `UI::PushStyleColor(UI::Col_Text, vec4(r,g,b,a))`
before `MenuItem` and `UI::PopStyleColor()` after.

## 3. Enumerating ALL selectable vehicles
Do NOT rely on scanning `app.ManiaTitles` (`MwFastBuffer<CGameManiaTitle@>`) —
it only lists titlepacks that *force* a `VehicleIdentId`, so it silently misses
TMUF (BayCar / CoastCar / RallyCar) and TM2 Speed / Alpine / Island.
Hardcode the full verified 11-car catalogue (Collection = "Vehicles", Author = "Nadeo"):
StadiumCar, CanyonCar, ValleyCar, LagoonCar, IslandCar, BayCar, CoastCar,
SpeedCar (= DesertCar), AlpineCar (= SnowCar), RallyCar, TrafficCar (unused, TM2 All).
Keep a dynamic `ManiaTitles` scan only as a de-duplicated extra, not the primary source.

## 4. Force / unlock a vehicle (the VehicleUnlock mechanism)
Verified members (`Openplanet4.json` 1.29.14):
`CGameManiaPlanet.LoadedManiaTitle` → `@CGameManiaTitle` with
`VehicleIdentId / VehicleIdentAuthor / VehicleIdentCollection : MwId`.
`MwId` has `GetName()` / `SetName(string)`.

- Unlock (restore the in-game "Select a model" prompt) = set all three to
  `MwId(0xffffffff)` (name "Unassigned").
- Force a specific car = `LoadedManiaTitle.VehicleIdentId.SetName("CanyonCar")`
  (and `VehicleIdentAuthor.SetName("Nadeo")`, `VehicleIdentCollection.SetName("Vehicles")`).
- The patch only takes effect after **re-entering the title / reloading the map**
  (the model is loaded at title entry, not live). Tell the user this.
- Save the title's original triple on load so `RevertPatch()` can restore it on
  disable / destroy (otherwise the forced car sticks after the plugin unloads).
