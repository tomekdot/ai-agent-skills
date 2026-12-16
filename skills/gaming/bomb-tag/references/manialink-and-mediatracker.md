# Manialink HUD, zone triggers and MediaTracker

Templates live in `src/pages/panel.xml` (HUD) and `src/pages/zone.xml`
(silent trigger). `panel.js` / `zone.js` call `fill(template, vars)` to
replace `{{API}}`, `{{ARENA}}`, `{{ZONES}}` or `{{ZONE}}`, and
`{{USER_LOOKUP}}` with the per-game snippet. `wrangler.toml` sets a `Text`
rule for `**/*.xml` and `**/*.txt` so Wrangler imports them as strings.

## Hard constraints (verified in game)

- **Legacy Manialink syntax only.** Use `posn`, `sizen`, colours as
  `RRGGBBAA`. The MediaTracker Manialink block does not parse v3 syntax
  (`pos`, `size`, `z-index`); a v3 template can render as bare text with no
  background.
- **ASCII only.** No Polish diacritics in XML or generated HUD text. Display
  names are transliterated (`L/l` for Polish L/l) and stripped to `20..7E` by
  `asciiField` in `src/format.js`. `zone_labels` are ASCII too.
- **No double hyphen inside XML comments.** The whole ManiaScript is placed
  in `<script><!-- ... --></script>`. XML comments cannot contain `--`, so a
  line like `TopName != "--"` inside the script produces a browser XML error
  ("Double hyphen within comment") and breaks the page. Use
  `TopName != ("-" ^ "-")` or avoid the literal. The unit test renders
  panel/zone templates for both games and asserts every `<!-- ... -->` body
  has no `--`.
- **`$s` text shadow prefix** is used on label values (`"$sBOMB TAG"`,
  `"$sWAITING"`) for readability over bright and dark scenes.
- **Scripting HTTP works in-game**: `Http.CreateGet(url, False)`,
  poll `Req.IsCompleted`, check `Req.StatusCode`, read `Req.Result`,
  `Http.Destroy(Req)`. Never reuse a destroyed request; set it to `Null`
  before creating a new one.
- **No `I2S()`** in this client build; use `TL::ToText(int)` and
  `TL::ToInteger(TL::SubText(...))` from `TextLib`.
- **URL cache**: MediaTracker caches Manialinks by URL. After deploying a
  template change, add or increment `&v=N` on the URL in the game.

## Game-specific user lookup

Selected when `/ml/hud.xml` or `/ml/zone` receives `game=tm2020`; otherwise
MP4 lookup is used. Never send `game=tm2020` for ManiaPlanet 4.

MP4 (`user-mp4.txt`):

```angelscript
Login = "";
Nick = "";
if (LocalUser != Null) {
  if (LocalUser.Login != "") Login = LocalUser.Login;
  if (LocalUser.Name != "") Nick = LocalUser.Name;
}
```

TM2020 (`user-tm2020.txt`):

```angelscript
Login = "";
Nick = "";
if (UserMgr != Null) {
  if (UserMgr.MainUserWebServicesInfo != Null) {
    if (UserMgr.MainUserWebServicesInfo.Login != "") Login = UserMgr.MainUserWebServicesInfo.Login;
    if (UserMgr.MainUserWebServicesInfo.DisplayName != "") Nick = UserMgr.MainUserWebServicesInfo.DisplayName;
  }
}
```

If TM2020 logs `Invalid access to parameter ... LocalUser`, `&game=tm2020`
is missing on at least one URL (HUD or a zone). If HUD shows "WAITING FOR
PROFILE", the login could not be read yet or the wrong lookup is selected.

## HUD panel (`src/pages/panel.xml`)

- Frame `panel` at `posn="-55 51 0" sizen="110 22"` (top-center), Milky
  Galaxy glass look: translucent white layers (`bgcolor="FFFFFF26"`), hairline
  frame quads, header band, phase accent line (gold active, purple cooldown,
  grey idle), animated quads for a bomb pulse, 14-segment fuse bar, points,
  event ticker.
- Elements are looked up by id via `Page.GetFirstChild("id")` cast to
  `CMlLabel` / `CMlQuad`: `title`, `status`, `target`, `timer`, `holderGold`,
  `holderCrim`, `leader`, `points`, `event`, `accIdle`, `accActive`,
  `accCool`, `b1..b4`, `sparkH`, `sparkV`, `fuse0..fuse13`. Add new UI
  elements with matching ids and declarations in `main()`.
- Polling: `/state?arena=...&zones=...&login=...&name=...&format=text` every
  2000 ms (gated by `LastState` and only one in-flight `StateReq`); `/board?
  arena=...&login=...&format=text` every 10000 ms (only when no state request
  is in flight, one `BoardReq`). Both use `TL::URLEncode`.
- Phase letters from `/state?format=text`: `A` active, `C` cooldown, `I`
  idle. Status text: `ACTIVE  <n> ONLINE  R<round>`, `COOLDOWN  R<round>`,
  `WAITING`. Holder line: crimson `YOU HAVE THE BOMB - RUN!` when `IsHolder
  == 1`; gold `BOMB HOLDER: <name>` otherwise; `NEW BOMB SOON` / `BOMB
  EXPLODED` in cooldown; `NO ACTIVE BOMB` when idle. Ticker maps
  `EventKind` (`defused! +N NAME`, `SCOUT BONUS +N NAME`, `BOOM! NAME -1`,
  `NEW BOMB HOLDER: NAME`) or shows `WAITING FOR PLAYERS...`.
- Fuse bar lights `ceil(TimeLeft / FuseTotal * 14)` segments (clamped 0..14);
  cooldown uses `pauseSec` as total.
- Bomb pulse uses `ML::Sin`/`ML::Cos` with `Now % 1400` / `Now % 2100`;
  quads use `Opacity` and `RelativeScale`. Do not add a custom window/HUD
  framework; keep static Manialink layout.

## Fixed-width text protocol

`/state?format=text` returns exactly 102 ASCII chars (padded, no newline).
`src/format.js` documents offsets; `panel.xml` parses them with
`TL::SubText(Line, offset, length)`. Summary:

| Offset | Len | Field |
|---|---|---|
| 0 | 3 | active player count |
| 3 | 3 | target zone |
| 6 | 3 | round number |
| 9 | 1 | phase `A`/`C`/`I` |
| 10 | 3 | seconds left |
| 13 | 3 | fuse/cooldown total seconds |
| 16 | 1 | requester is holder (`1`/`0`) |
| 17 | 16 | holder name (right padded, fallback `--`) |
| 33 | 16 | leader name |
| 49 | 3 | requester points |
| 52 | 3 | leader points |
| 55 | 4 | event serial |
| 59 | 8 | event kind (space padded) |
| 67 | 16 | event player name |
| 83 | 3 | event points magnitude |
| 86 | 16 | target zone label |

`/board?format=text` returns exactly 28 ASCII chars: players count (3), top
name (16), top points (3), requester rank (3), requester points (3). Empty
top name is `--`; HUD hides leader if top name is empty or `--`.

When changing field widths/offsets, update all three: `src/format.js`,
`src/pages/panel.xml` parsing/display, and `test/logic.test.mjs` (line length
and round-trip assertions).

## Silent zone trigger (`src/pages/zone.xml`)

- Draws nothing. Reads login/nick with the same per-game lookup, builds
  `{{API}}/zone?arena={{ARENA}}&id={{ZONE}}&login=...&name=...`, retries a
  non-200 up to 3 attempts with a 600 ms backoff, exits after 200. It is a
  short-lived trigger clip, not a HUD.
- MediaTracker setup per zone: new clip with Manialink block -> URL
  `/ml/zone?arena=1&id=N` (+ `&game=tm2020` on TM2020); **Block without end
  OFF**; **Stop when leave trigger ON**; clip duration short (~0.5-1.5 s);
  set **Condition** to that zone's trigger. Player must be in the trigger for
  the clip to run and report.
- Before any `/state` or HUD poll creates the arena row, `/zone` returns
  `idle`; start the HUD/state first in tests and live maps.
- Repeating a trigger is safe/idempotent; do not "dedupe" by IP.

## MediaTracker installation summary

1. Enter map editor -> MediaTracker.
2. Add HUD clip: Manialink block URL
   `https://bomb-tag.tomekdot.workers.dev/ml/hud.xml?arena=1&zones=6`
   (+ `&game=tm2020` on TrackMania 2020). Turn **Block without end ON**;
   put the clip in the in-game clip group (`ClipGroupInGame`).
3. Add one clip per zone (`N = 1..6`, same `arena` as HUD):
   URL `https://bomb-tag.tomekdot.workers.dev/ml/zone?arena=1&id=N`
   (+ `&game=tm2020` on TM2020), block-without-end OFF, stop-when-leave-
   trigger ON, short duration, Condition = trigger N.
4. Optional zone names (need `RESET_TOKEN`):
   `https://bomb-tag.tomekdot.workers.dev/labels?arena=1&key=TOKEN&set=1:Bridge,2:Tunnel,3:Ramp,4:Dock`
   (ASCII, max 16 chars; HUD shows `ZONE N <LABEL>`).
5. Test map locally/on server: holder entering target zone -> `defused`,
   other players -> `scout` once, wrong zone -> `miss`; verify via
   `/board?arena=1` and `/events?arena=1`.

## Troubleshooting

- **XML error at line/column "Double hyphen within comment"** -> remove `--`
  from the script/strings inside the comment; use `"-" ^ "-"`.
- **Bare text / no styling in HUD** -> someone changed legacy syntax to v3;
  restore `posn`/`sizen`/`RRGGBBAA`.
- **Old HUD still shown after deploy** -> add/increment `&v=N` in URL.
- **Trigger does nothing** -> check `/zone` vs `/ml/zone` URL, block-without-
  end OFF, stop-when-leave-trigger ON, Condition points at the trigger,
  clip is active/in in-game group, arena is not idle (poll `/state` or HUD
  first), and `/events?arena=1` shows the entry.
- **HUD stuck WAITING FOR PROFILE / TM2020 log `LocalUser`** -> missing
  `&game=tm2020` on HUD or any zone URL, or wrong game flag.
- **`/zone` returns `busy`** -> optimistic write lost 6 races; retry safely
  (no double points). **403** -> missing/wrong `key` or missing secret.
- **All HUD text shows `--` or too long** -> ASCII name sanitization or
  fixed-width offset mismatch; run `npm test` and check format offsets.
