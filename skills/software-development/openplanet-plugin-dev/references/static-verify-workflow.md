# Static verification of .as sources (no compiler in workspace)

There is no offline AngelScript compiler — the only true compile happens in the
game runtime (Automation role greps `Openplanet.log`). When a Developer/Tester
role must verify a new module before the game is available, run this ad-hoc
static pass (Python, throwaway script in `%TEMP%` with a `hermes-verify-`
prefix; delete it after):

## HOW to query Openplanet4.json (the grep that "returns zero" is a false negative)

`Openplanet4.json` is a **single-line** file (no newlines), so line-based tools
(`read_file`, `grep -n`, ripgrep over "lines") misbehave. MORE IMPORTANTLY, the
DB contains **only game Nod-class reflection** under `ns.Game.<Class>.m[]`
(entries `n`=name, `t`=type) — plus an inherited parent pointer `p` on each
class. It does **NOT** enumerate the Openplanet script API: `IO::`, `UI::`,
`Time::`, `Path::`, `Json::`, `Icons::`, `Text::`, and globals like
`getExceptionInfo()` are Openplanet script namespaces that live in the engine,
not in this DB. So grepping the JSON for `UI::TextDisabled`,
`IO::FromUserGameFolder`, `getExceptionInfo`, `SetClipboard`, etc. returns
**zero matches BY DESIGN** — that is NOT evidence the member is missing.

✅ Correct, reliable procedure (Python, throwaway script):

```python
import json
db = json.load(open("<GameDir>/Openplanet4.json"))
game = db["ns"]["Game"]

# 1) confirm a class + member exist (handle inheritance via 'p')
def has_member(clsname, member, ns=game):
    cls = ns.get(clsname)
    while cls is not None:
        for m in cls.get("m", []):
            if m["n"] == member:
                return True, m.get("t")
        p = cls.get("p")          # parent class name, or absent
        cls = ns.get(p) if p else None
    return False, None

print(has_member("CGameEditorPluginMap", "SaveMap"))          # True, <type>
print(has_member("CGameCtnEditorFree", "PluginMapType"))      # walks up to
                                                              # CGameCtnEditorCommon
# 2) dump every member of a class (incl. inherited) for a quick eyeball:
def members_of(clsname, ns=game):
    out, cls = {}, ns.get(clsname)
    while cls is not None:
        for m in cls.get("m", []):
            out.setdefault(m["n"], m.get("t"))
        p = cls.get("p"); cls = ns.get(p) if p else None
    return out
```

Rule of thumb for the report:
- **Game-class native** (`CGameCtnChallenge.MapName`, `CGameEditorPluginMap.SaveMap`,
  `CGameCtnBlock.WaypointSpecialProperty`, editor `Challenge/Cursor/PluginMapType`
  via parent) → MUST be confirmed present in the JSON with this walk.
- **Script-namespace native** (`UI::ListBox`, `IO::IndexFolder`, `Time::Stamp`,
  `Json::ToFile`, `Icons::Save`, `getExceptionInfo()`) → confirmed against the
  trusted list / known Openplanet API, NOT against this DB. State explicitly in
  the report that the DB does not enumerate them so a zero-grep is expected.
- `Path`, `Time`, `Json`, `IO`, `UI`, `Text`, `Icons` are NOT top-level keys in
  the JSON (`"top-level keys: ['op','mp','ns']"`) — don't waste a turn grepping
  for them there.

## Checks that catch real MP4 breakage

1. **Balance**: count `{}`, `()`, `[]` — but only AFTER stripping string
   literals and comments, otherwise counts are wrong:
   ```python
   s = re.sub(r'\"(\\.|[^\"\\\\])*\"', '\"\"', code)
   s = re.sub(r'//.*', '', s)
   s = re.sub(r'/\\*.*?\\*/', '', s, flags=re.S)
   ```
2. **Banned-call scan on the comment-stripped text** — pitfall: scanning raw
   source gives false positives when the header comment says e.g.
   "(no UI::InputInt3)". Scan for real call forms with the open paren:
   `UI::InputInt3(`, `tostring(`, `char(`.
3. **Module-pattern conformance** (MapForge-style plugins): class derives the
   base module class, `TabName()/TabIcon()/Render()` carry `override`,
   `g_modules.Register(XModule());` present in `Main.as`.
4. **wstring wrap check**: any `.Name` of BlockModel/Map concatenated into a
   string should appear wrapped as `string(x.Name)`.
5. **Mutation safety**: every block-placing loop should show
   `CanPlaceBlock(` before `PlaceBlock(`, inside `try { } catch` with
   `getExceptionInfo()`.

Report the verdict honestly as "static verification only, final compile is the
game runtime's job" — never claim a clean compile you didn't run.

## Prove the gate is non-vacuous before trusting a CLEAN verdict

A gate that scans for a bug it cannot find always reports success. After a
passing run, inject a known-bad construct into a **sandbox copy** and re-run
the same gate; it must report FAIL. A `CLEAN` verdict from a gate you have
never falsified is nearly worthless — it is indistinguishable from a gate
that silently fails to parse its input.

```python
# e.g. substitute a member that does not exist, assert the gate rejects it
bad = src.replace("app.RootMap.VehicleName", "app.RootMap.NoSuchMember")
assert not has_member("CGameCtnChallenge", "NoSuchMember")   # gate catches it
```

## Global-symbol resolution: catch used-but-undeclared before the reload

AngelScript gives no warning for a symbol that is never declared — it only
appears as `ERR : Identifier 'X' is not declared` at the next reload. Renaming a
global (or adding a new one) and missing a reference is the single most common
self-inflicted compile failure in a multi-file plugin, because the declaration
lives in a *different* file from the use.

Run this over the whole `src/` tree before every reload. It is cheap and it
catches exactly the class of error a brace-balance pass cannot see:

```python
import re, glob, os
files = sorted(glob.glob(SRC + r"/**/*.as", recursive=True))

declared = set()
for f in files:
    s = open(f, encoding="utf-8").read()
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S); s = re.sub(r"//[^\n]*", "", s)
    # scalars, containers, and Namespaced@ handles all declare globals
    for pat in (r"\b(?:int64|int|uint|uint64|float|bool|string|double)\s+(?:@)?(g_\w+|S_\w+)",
                r"\b(?:array<\w+>|dictionary)(?:@\s*|\s*)(g_\w+)\s*(?:=\s*\w+\(\))?",
                r"\b\w+::\w+@\s+(g_\w+)\s*="):
        declared.update(m.group(1) for m in re.finditer(pat, s))

used = {}
for f in files:
    s = open(f, encoding="utf-8").read()
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S); s = re.sub(r"//[^\n]*", "", s)
    for m in re.finditer(r"(?<![\w.@])([gS]_\w+)", s):
        used.setdefault(m.group(1), set()).add(os.path.basename(f))

missing = {k: v for k, v in used.items() if k not in declared}
for k, v in sorted(missing.items()):
    print(f"UNDECLARED {k} used in {sorted(v)}")
```

The three declaration patterns matter: a plain `int64 g_X`, a container
`dictionary g_X = dictionary()`, and a namespaced handle
`UI::Texture@ g_X = null;`. Missing the third is how a namespaced handle gets
falsely reported — reconcile any hit against the three forms before believing it.

**After a rename, grep for the old name too** — a stale reference inside a
`ResetModelScore()`-style helper is invisible in the declaration file and
survives a review that only checks the new name exists. Fold this into the same
pass: `grep -rn "OldName" src/`.

## Argument-count check after changing a function signature

Threading an extra `&out` parameter through a plugin touches the declaration
*and* every call site. Regex arity counting over the whole file miscounts when
a doc comment or an earlier declaration contains the same name, so confirm
real call sites by scanning code lines only (skip lines starting with `//`, `*`,
`/**`, and require a lowercase/identifier first argument or a known local):

```python
re.search(rf"(?<![\w.]){name}\s*\(\s*[a-zA-Z_]", line)   # real invocation
```

Grep for stale references to sources you deleted (`grep -rn "OldName" src/`,
including header comments) so a removed member is not still described in prose.

## Patching indentation-sensitive code: verify, then repair by line index

The `patch` tool **mangles replacement blocks in two distinct ways**, and the
second is far more destructive than the first:

1. **Re-indent drift** — it shifts a whole indented region (observed: a nested
   `try/except` in Python and a UI block in AngelScript both picked up 4 extra
   spaces, producing `IndentationError` / broken nesting that the first
   `old_string` match did not reveal).
2. **Line deletion** — when the block it rewrites spans a function boundary it
   can swallow the lines *between* the matched regions: observed losing a
   `return "";`, a closing `}`, and an entire doc-comment + function signature
   in one edit, leaving the next function's body executing at file scope. This
   compiles as unbalanced braces, or worse, as valid-looking nonsense.

After any patch to indentation-sensitive or function-adjacent code:

1. Re-read the patched region and compare leading whitespace to the surrounding
   lines — do not trust the diff summary, it reports success either way.
2. Check the **line count** of the region you replaced, not just its content:
   a silently shorter function is the signature of a deletion.
3. Re-run a syntax/compile check immediately (`python -m py_compile`, or the
   brace/paren balance pass for `.as`).
4. If the tool re-applies bad output a second time, stop patching and repair the
   exact line range by index with a small Python read/modify/write.

Two attempts is the limit; a third `patch` against the same region will fight
you. Balance checks belong to the same pass — indentation damage in a language
without significant indentation shows up as unbalanced braces.

**Restore from git instead of hand-repairing a deleted region.** When a patch
eats lines you did not intend to touch, the canonical text is one command away,
and hand-retyping a function from memory is how a second, subtler bug gets in:

```bash
git -C <plugin-dir> show HEAD:src/<path>.as | sed -n '<start>,<end>p'   # canonical body
git -C <plugin-dir> diff -- <path>                                      # what actually changed
```

Then splice that exact text back by line index and **prove the repair with a
structural diff**: `git diff` filtered to non-comment lines must show *only*
your intended edits. If the repaired function appears in the diff at all, it is
still not byte-identical to the original — investigate rather than ship it.

## A count constant and its switch/case list must agree

Any "N items in a picker" constant paired with a `switch (index) { case 1..N }`
is two sources of truth that drift silently — bumping the constant to advertise
more classes while the switch still returns `""` past the old range yields a
dropdown whose extra entries are unreachable blanks. Assert the agreement
mechanically:

```python
cases = [int(c) for c, _ in re.findall(r'case (\d+): return "(\w+)"', src)]
count = int(re.search(r"SUPPORTED_COUNT = (\d+)", src).group(1))
assert max(cases) == count and len(cases) == count, "picker list/count drift"
```

Run this whenever a picker, index-to-item map, or numbered hotkey table changes.

## Proven mutation pattern: grid/array replication of an existing block

Source block = block under `EditorContext.Cursor.Coord` (nat3) or a manual
coordinate; find it by iterating `Map.Blocks` and matching `CoordX/Y/Z` (uint).
Reuse `src.BlockModel` and `CGameEditorPluginMap::ECardinalDirections(int(src.BlockDir))`
instead of `GetBlockModelFromName`. Loop the grid, **skip the origin cell
(0,0,0)** so the source isn't double-placed, skip negative coords, gate each
`PlaceBlock` behind `CanPlaceBlock(model, int3, dir, true, 0)`, then call the
context's refresh (`PluginMapType.AutoSave()` guarded by try/catch). Working
example: `MapForge/src/Modules/ArrayMultiplier.as`.
