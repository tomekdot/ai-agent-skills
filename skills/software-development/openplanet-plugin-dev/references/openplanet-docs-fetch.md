# Fetching Openplanet docs & plugin data (verified, 2026-08)

When you need fresh API signatures or the live plugin list (not just the bundled
reflection DB / `api-signatures.md`), fetch from openplanet.dev. These methods
were verified to work from a headless shell (curl / python urllib) — the in-app
browser needs remote-debugging approval and is NOT required.

## API reference pages (per namespace)
Each namespace has its own page; `curl` works directly (no JS needed):
```
curl -sS -m 25 "https://openplanet.dev/docs/api/<Ns>" -o op_<Ns>.html
```
Known namespaces (32 total): Audio, Auth, Crypto, Dev, Discord, Display, Fids,
global, Icons, Import, Internal, IO, Json, Math, Meta, Net, nvg, Path,
Permissions, Reflection, Regex, Settings, SQLite, Text, Time, UI, XML, string,
mat3, mat4.

Parse signatures out of the HTML (strip `<script>`/`<style>`, then regex
`\b([A-Za-z_]\w*)\s*\(([^)]*)\)\s*(?::\s*([^\n;]+))?`). Note: `UI::BeginTabBar(id,
flags)` RETURNS bool; `UI::BeginTable`/`UI::ListBox` DO exist; `Net::HttpGet/
Post(url, data, ct)` return a started `Net::HttpRequest@`.

## Live plugin directory (NOT the JS-rendered /plugins/ page)
The `/plugins/` HTML page is JS-rendered — `curl` only yields sort links
(`/plugins/newest`, `/plugins/popular`, …), no plugin cards. The working source
is a JSON API:
```
curl -sS -m 30 "https://openplanet.dev/api/plugins"
```
Returns `{"items":[ {identifier, name, games, description, url, version, …} ]}`.

**Critical:** the plugin page URL is `https://openplanet.dev/<url>` where `url`
is the `url` field from the JSON (e.g. `plugin/carswitcher` — lowercase, no "s"),
NOT `https://openplanet.dev/plugins/<identifier>`. The latter 404s.
```
# fetch every plugin page
for it in items:
    html = urllib.request.urlopen("https://openplanet.dev/" + it["url"]).read()
    save(it["identifier"] + ".html")
```
Each item's `games` array is the cross-game tag set (Trackmania / Maniaplanet 4 /
Trackmania Turbo / TrackMania Forever) — use it to build a varied corpus.

## Unpacking a .op plugin
`.op` is a plain ZIP. To study a plugin's source:
```python
import zipfile
z = zipfile.ZipFile("Plugin.op"); z.extractall("out/")
# members: info.toml, src/*.as, possibly a native .dll
```

## Changelog / release notes endpoint
`https://openplanet.dev/changelog` is gone (404), so plugins that fetch release
notes need a live URL: `https://openplanet.dev/download/v4` for ManiaPlanet 4
(verified 200, HTML has version headings). Check with
`curl -s -o /dev/null -w '%{http_code}\n' -L <url>` before hard-coding any
openplanet.dev path — several obvious-looking paths 404 even though the API works.

## Why this matters
`Openplanet4.json` (reflection DB) is the ground truth for game natives, but
openplanet.dev/docs is the living API + the plugin ecosystem. Fetch when you
suspect the bundled dumps are stale or you need a plugin example for a specific
game. Keep fetched pages under `vendor/` in a repo so they're reproducible.
