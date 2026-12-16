# Testing, deployment and durability

## 1. Unit tests (`npm test`)

`node --test test/*.test.mjs` - zero dependencies, pure logic + template
assertions. Sample inventory (16 tests):

- format helpers: login safe chars, display-name sanitization, ASCII field.
- 102-char state line round-trips every field; 28-char board line rank/points.
- config clamping and fuse-min coherence.
- deterministic zone/holder selection avoids repeats/previous holder.
- solo first `/state` starts round; solo defuse scores/rotates zone; third
  consecutive defuse triggers combo.
- scout once per cycle, wrong zone miss.
- explosion loses 1 point (never below 0), cooldown blocks zones, next holder
  starts after cooldown.
- idle arena ignores zones until `/state` wakes it.
- multiplayer defuse passes bomb to another active player.
- `buildView` + sort order; no extra fields.
- Manialink templates: ASCII-only, legacy syntax only (`posn`/`sizen`/
  `RRGGBBAA`, no v3 `pos=`/`size=`), every script id present, **no `--` in
  XML comments**.
- HUD script polls `/state` and `/board` with documented offsets.

Run from the `bomb-tag` project root. If a template edit breaks anything,
the template test renders both MP4 and TM2020 variants and validates XML
comments/ASCII. No test requires network or wrangler.

## 2. Live smoke test (`npm run smoke`)

`scripts/smoke.mjs` talks to a live Worker (default production URL; override
`BASE_URL`). It reads `RESET_TOKEN` from env or untracked `.dev.vars`. Uses a
throwaway arena `smoke-xxxxxx`, never arena `1`, and always cleans up in
`finally` (`/labels?...&clear=1`, `/reset?...`).

31 checks:

- `/` lists routes.
- `/ml/hud.xml` MP4: ASCII, no unfilled `{{`/`}}`, points at own `/state` and
  `/board`, uses `LocalUser`; TM2020 variant (`&game=tm2020`) uses
  `UserMgr.MainUserWebServicesInfo`.
- `/ml/zone?arena=...&id=3`: ASCII, reports to own `/zone?...&id=3`.
- `/state` first poll starts active round; solo holder; second player joins
  and is not holder; target zone in range.
- 102-char state line; wrong zone `miss`; non-holder target first `scout`;
  repeat `noop`; holder target `defused`; repeat old zone `miss`.
- board JSON both players, points: holder +1 defuse, scout +1, total 2;
  board text line 28 chars.
- events contain `start`, `scout`, `defuse`.
- reset without key -> 403; labels set/read/wrong-key 403/clear; reset true;
  board empty after reset.

Expected output: `31/31 checks passed`; exit 0. If any check fails, script
still cleans up. For local development run `wrangler dev` and set
`$env:BASE_URL = "http://127.0.0.1:8787"` (apply schema locally first).

## 3. Manual curl checks

Use arena `test1` (never `1`). Start via `/state`, then test zones using
logins/holder inferred from `isHolder` in `/state` JSON (the JSON exposes
`isHolder`, `holderName`, not holder login). Example PowerShell:

```powershell
$w = "https://bomb-tag.tomekdot.workers.dev"
curl.exe -s "$w/"
curl.exe -s "$w/ml/hud.xml?arena=test1&zones=4"
curl.exe -s "$w/ml/hud.xml?arena=test1&zones=4&game=tm2020"
curl.exe -s "$w/state?arena=test1&zones=4&login=alice&name=Alice"
curl.exe -s "$w/state?arena=test1&zones=4&login=bob&name=Bob"
curl.exe -s "$w/zone?arena=test1&id=WRONG&login=bob&name=Bob"
curl.exe -s "$w/zone?arena=test1&id=TARGET&login=bob&name=Bob"
curl.exe -s "$w/zone?arena=test1&id=TARGET&login=alice&name=Alice"
curl.exe -s "$w/board?arena=test1"
curl.exe -s "$w/events?arena=test1&limit=20"
```

Clean up:

```powershell
curl.exe -s "$w/labels?arena=test1&key=KEY&clear=1"
curl.exe -s "$w/reset?arena=test1&key=KEY"
curl.exe -s "$w/board?arena=test1"   # rows: []
```

`/reset` and `/labels` writes without correct `key` must return 403. If the
token is lost, set a new Worker secret (`wrangler secret put RESET_TOKEN`;
this ships a new version) and update local `.dev.vars`. Use `curl.exe` or
Node `fetch`, not `Invoke-WebRequest` in non-interactive shells. Redirecting
Node JSON output in PowerShell may add a UTF-8 BOM; strip `\uFEFF` before
`JSON.parse`.

## 4. Production clean-state verification

After smoke/manual/SQL testing, confirm no test rows remain:

```powershell
wrangler d1 execute bomb-tag-db --remote --json --command "SELECT (SELECT COUNT(*) FROM arenas) AS arenas, (SELECT COUNT(*) FROM players) AS players, (SELECT COUNT(*) FROM events) AS events, (SELECT COUNT(*) FROM zone_labels) AS zone_labels;"
```

Expect all four zero outside a live event. Smoke cleanup is the primary path;
if rows remain, delete by `arena LIKE 'smoke-%'` (or the test arena id) with
`wrangler d1 execute bomb-tag-db --remote --command "DELETE FROM ..."` and
re-check. Never reset arena `1` during someone's live map.

## 5. Deploy and schema workflow

Prerequisites: Cloudflare account, `wrangler` (here v4.164.0), Node 24.
From project root:

```powershell
wrangler deploy
```

`wrangler deploy` uploads Worker code only; D1 data persists across deploys
and never gets wiped by redeploy. Schema changes:

```powershell
# edit schema.sql first, then apply to remote D1
wrangler d1 execute bomb-tag-db --remote --file=schema.sql -y
```

Set/rotate secret:

```powershell
wrangler secret put RESET_TOKEN
```

Own instance from scratch: `wrangler login`, `wrangler d1 create bomb-tag-db`
(copy `database_id` into `wrangler.toml`), apply `schema.sql` with
`--remote`, set `RESET_TOKEN`, `wrangler deploy`. Local dev: apply schema with
`--local`, `wrangler dev`, then smoke with `BASE_URL`.

After deploying a Manialink change, bump `&v=N` in the in-game URL because
MediaTracker caches Manialinks by URL (even with `Cache-Control: no-store`).
For HUD changes, also check live `/ml/hud.xml` XML parses cleanly (e.g. .NET
`XmlDocument` or a browser) and has ASCII-only, no `--` in comments.

## 6. In-game verification (MediaTracker)

You cannot fully verify the look/feel without the game; the automation here
proves HTTP/XML/logic only. Manual in-game steps:

1. Put the HUD clip and zone clips into the map (see
   `references/manialink-and-mediatracker.md` for exact flags).
2. Test map; HUD must show `WAITING`/`ACTIVE`, timer and zone target within
   ~2 s of entering. Zone trigger as holder on target -> `DEFUSED!` ticker
   and board points increase; wrong zone does nothing visible.
3. Verify `/state?arena=1`, `/board?arena=1`, `/events?arena=1` show state,
   points and events matching the game.
4. If the page looks broken, check game log for ManiaLink parse errors;
   remember `&game=tm2020` only for TM2020 and `&v=N` cache busting.

## 7. Durability / "will it work in 2030?"

- Nothing expires by date: Worker keeps serving while the Cloudflare account
  is active and the deployment exists; D1 stores SQLite persistently,
  independent of Worker code deployments.
- `compatibility_date = "2026-12-15"` pins Worker runtime semantics so future
  platform changes should not silently alter behavior (bump deliberately and
  retest if ever needed).
- Risks are operational/business, not a code expiry: account suspension or
  deletion, plan/pricing/limits changes for free tier, unpaid paid plan,
  `workers.dev` subdomain availability. No guarantee Cloudflare exists in
  2030; there is no self-expiring mechanism in this project.
- Recommended backup to SQL:

  ```powershell
  wrangler d1 export bomb-tag-db --remote --output backup-bomb-tag.sql
  ```

  import/restore via `wrangler d1 execute ... --file=...` or any SQLite/D1
  loader. Keep the export outside the repo; verify row counts after restore.
