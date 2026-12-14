# Openplanet API signatures (verified against openplanet.dev/docs, 1.29.x)

> Dumped from https://openplanet.dev/docs/api/<Ns> on 2026-08-19. Use this as the
> authoritative signature list for the namespaces plugins use most. It
> complements (and repairs) the older `openplanet-core-json.md` (which was
> pruned). When in doubt, re-fetch the live docs page.

## Net (simple HTTP — fire-and-forget helpers return a started request)
`Net::HttpGet/HttpPost/...` return a **started** `Net::HttpRequest@` (NOT a string).
You poll it for completion in `Update()`:

- `Net::HttpRequest@ Net::HttpGet(const string&in url)`
- `Net::HttpRequest@ Net::HttpPost(const string&in url, const string&in data = "", const string&in contentType = "application/x-www-form-urlencoded")`
- `Net::HttpRequest@ Net::HttpPut(...)`, `Net::HttpDelete(...)`, `Net::HttpPatch(...)`, `Net::HttpHead(...)`
- `Net::UrlEncode(const string&in str)` / `Net::UrlDecode(const string&in str)`

```angelscript
// in a button handler:
@g_req = Net::HttpPost(webhook, payload, "application/json");  // auto-starts
// in Update():
if (g_req !is null && g_req.Finished()) {
    int code = g_req.ResponseCode();
    string body = g_req.String();   // response body
    @g_req = null;
}
```
Warning: there is **no synchronous `string Net::HttpPost(...)`** and **no
`req.Execute()`** — `Net::HttpRequest` is async, started by the `HttpXxx` helper.
(Do NOT call `req.Start()` again — `HttpGet/Post` already started it.)

## UI (selected signatures)
- `UI::BeginTabBar(const string&in id, int flags = UI::TabBarFlags::None)` → **returns bool**
- `UI::BeginTabItem(const string&in label, int flags = UI::TabItemFlags::None)` → bool
- `UI::BeginTabItem(const string&in label, bool&out open, int flags = ...)` → bool
- `UI::IsMouseClicked(MouseButton button = UI::MouseButton::Left, bool repeat = false)`
- `UI::BeginChild(const string&in id, const vec2&in size, bool border, int flags = ...)`
- `UI::BeginTable(const string&in id, int columns, int flags = UI::TableFlags::None, const vec2&in outer_size = vec2())`  **(it EXISTS)**
- `UI::ListBox(const string&in id, const vec2&in size = vec2())`  **(it EXISTS)**
- `UI::Begin(const string&in title, bool&out open, int flags = ...)` → bool
- `UI::Text`, `UI::TextWrapped`, `UI::Button`, `UI::InputText`, `UI::SameLine`,
  `UI::Separator`, `UI::Indent`, `UI::Dummy` — standard imgui, unchanged.
- Mouse buttons enum: `UI::MouseButton::Left` / `Right` / `Middle`.

## Json
- `Json::Object()` → `Value@`
- `Json::Array()` → `Value@`
- `Json::Parse(const string&in json)` → `Value@`
- `Json::Write(const Value@ value, bool pretty = false)` → `string`
- `Json::FromFile(const string&in filename)` → `Value@`
- `Json::ToFile(const string&in filename, const Value@ value, bool pretty = false)`
- `Value` members: `Json::Type GetType() const`, `Get(const string&in key)`,
  `Get(const string&in key, const Value&in def) const`, `bool HasKey(const string&in key) const`,
  `string[]@ GetKeys() const`, `void Add(Json::Value@)`, `Remove(int)` / `Remove(const string&in)`,
  `opIndex[string]` / `opIndex[int]`, `uint get_Length() const`.

## IO
- `IO::FromStorageFolder`, `IO::FromDataFolder`, `IO::FromAppFolder`,
  `IO::FromUserGameFolder(const string&in filename)` → full path string
- `IO::FileExists`, `IO::FileSize`, `IO::FileCreatedTime`, `IO::FileModifiedTime`
- `IO::Delete`, `IO::Copy(path, target)`, `IO::Move(path, target)`
- `IO::FolderExists`, `IO::CreateFolder(path, bool recursive = true)`,
  `IO::DeleteFolder(path, bool recursive = false)`
- `IO::IndexFolder(const string&in path, bool recursive)` → `string[]`
- `IO::SetClipboard(const string&in text)`

## Json — the `string()` conversion THROWS on a non-string value
`Json::Value` exposes `GetType()` → `Json::Type` (`Unknown/String/Number/Object/Array/Boolean/Null`)
and implicit conversions `opImplConv()` to `string`, `int`, `float`, `double`, `bool`.

**Never blindly write `string(val.Get("x"))` on JSON written by Python.**
`opImplConv` to `string` **raises `Json value is not a string!`** when the field is a
number or bool, and the exception propagates out of the whole render callback
(e.g. `Render() → RenderHudOverlay() → UpdateLatestExternalDetection()`), leaving a
dangling `UI::Begin` stack ("Unrolling dangling script UI stack" WARN). Python's
`json.dumps` writes `0.56` and `false` as **numbers**, so a perfectly valid file
crashes the plugin every frame.

Always type-check first:
```angelscript
Json::Value@ f = val.Get("confidence");
if (f !is null && f.GetType() == Json::Type::Number) value = float(f);
```
Verified signatures: `Value@ Json::FromFile(const string&in)`, `Json::Value@ Get(const string&in key)`,
`bool HasKey(const string&in key) const`, `Json::Type GetType() const`, `string[]@ GetKeys() const`.

## Text (was `string::` in older builds — MOVED to `Text::` in 1.29.x)
- `Text::Join(const string[]&in arr, const string&in delimiter)` → string
- `Text::Repeat(const string&in str, int count)` → string
- `Text::ParseInt/ParseInt64/ParseUInt/ParseUInt64/ParseFloat/ParseDouble`
- `Text::TryParseInt(...)` etc. (out-param variants)
- `Text::Format(const string&in format, <int/uint/float/double/...>)` — many overloads
- `Text::FormatGameColor(const vec3&in)`, `Text::StripFormatCodes(const string&in)`
- `Text::EncodeHex/DecodeHex`, `Text::EncodeBase64/DecodeBase64`

## string (only Join/Repeat remain, now under Text::)
- `string::Join` / `string::Repeat` are GONE in 1.29.x — use `Text::Join` / `Text::Repeat`.

## Time — Stamp vs Now vs Parse (they are NOT interchangeable)
**Parenthesis note first, because it is the easy mistake:** `Time::Stamp`,
`Time::Now`, `Time::MilliStamp`, `Time::MicroStamp` and `Time::FrameCount` are
**properties — no parentheses**. `Time::Format`, `Time::FormatString` and
`Time::Parse` are **functions**. See the property/function table below; adding
`()` to a property is a compile error, not a runtime one.

- `int64 Time::Stamp` — **POSIX wall-clock seconds**. This is the only one
  comparable to a file timestamp, `Date.now()`, or Python `time.time()`.
- `int64 Time::MilliStamp` / `Time::MicroStamp` — same epoch, finer resolution.
- `uint64 Time::Now` — **milliseconds since engine/script start**, NOT wall clock.
  Comparing it against a file mtime or a date field yields a meaningless number.
- `Info Time::Parse(int64 stamp = -1)` / `ParseUTC(...)` — returns an `Info` struct
  (`.Year/.Month/.Day/...`), **not a number**. `int64(Time::Parse())` will not compile
  and `Time::Parse()` used where a number is wanted is the classic mix-up — reach for
  `Time::Stamp` when you are comparing times.
- `Time::FormatString(const string&in format, int64 stamp = -1)` (strftime-style codes)
- `Time::FormatStringUTC(...)`
- `Time::Format(uint64 time, bool fractions = true, bool forceMinutes = true, bool forceHours = false, bool short = false)` and the same overload taking `int64`
- `int64 Time::ParseFormatString(const string&in format, const string&in stamp)`
- `uint64 Time::ParseRelativeTime(const string&in time)`
- `uint64 Time::FrameCount`

Rule: **file/stamp comparisons use `Time::Stamp`** (no parens); formatting a
duration for humans is better done with your own age helper than `Time::Format`,
which renders a raw interval and reads oddly past an hour ("135 days" is clearer
than "3240:00:00").

## Property vs function — the `get_X()` trap
Openplanet exposes some namespace members as **properties**, declared in the reflection
DB with a `get_` prefix but **called without parentheses**:

| Declared as | Called as | Example |
|---|---|---|
| `uint64 get_Now()` | property | `Time::Now` ✔ |
| `int64 get_Stamp()` | property | `Time::Stamp` ✔ |
| `int64 get_MilliStamp()` / `get_MicroStamp()` / `get_FrameCount()` | property | `Time::MilliStamp` ✔ |
| `string Format(uint64, bool, bool, ...)` | function | `Time::Format(x, false, false)` ✔ |
| `string FormatString(const string&in, int64)` | function | `Time::FormatString("%H:%M")` ✔ |
| `Info Parse(int64 stamp = -1)` | function | `Time::Parse()` → returns an **Info struct**, NOT a timestamp |

Writing `Time::Stamp()` fails compilation with
`ERR : Expression doesn't form a function call. 'Stamp' evaluates to the non-function type 'int64'`.

**How to tell them apart:** anything whose declared name starts with `get_` in
`OpenplanetCore.json` is a property (no parens); anything with a real return type in
`functions[]` is a function (parens). A static scan that flags every `Ns::X()` where
`X` is a `get_`-prefixed property catches this before you burn a reload cycle:

```python
props = {p["ns"]: {p["name"] for p in d["props"] if p["ns"] == ...}}
# then regex r"\b(\w+)::(\w+)\s*\(\s*\)" over comment-stripped sources
```

## Meta
- `Meta::OpenplanetVersion()`, `Meta::OpenplanetVersionDate()`,
  `Meta::OpenplanetVersionGitCommit()`, `Meta::OpenplanetVersionGitBranch()`,
  `Meta::OpenplanetBuildInfo()`
- `Meta::ExecutingPlugin()`, `Meta::AllPlugins()`, `Meta::UnloadedPlugins()`
- `Meta::GetPluginFromID(const string&in id)`, `Meta::GetPluginFromSiteID(int)`
- `Meta::LoadPlugin/UnloadPlugin/ReloadPlugin`, `Meta::OpenSettings(Plugin@ = null)`,
  `Meta::SaveSettings()`, `Meta::IsDeveloperMode()`
- `Meta::OpenTextEditor(const string&in path, int line = 0)`
- `Meta::StartWithRunContext(...)` — coroutine launch (advanced).

## Reflection (read-only MP4 member access)
- `Reflection::GetMethodsFromType`, `Reflection::GetMembersFromType`, etc.
  (use to verify a native before first use — see `mp4-api-verified.md`).

## Icons
- `Icons::List`, `Icons::Sitemap`, `Icons::Save`, `Icons::Pencil`,
  `Icons::Circle`, `Icons::Search`, etc. — string constants resolved by Openplanet's
  icon font. Safe to use in tab labels / buttons (they render as glyphs).
